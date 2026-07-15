#!/usr/bin/env python3
"""
scheduler_price_update.py
=========================
Runs "Update Prices (FULL Mode)" every weekday at 5:30 PM IST.

Holiday detection
-----------------
  Fetches ONE_DAY candle for NIFTY for today after market close.
  If the API returns data  → trading day  → run update.
  If the API returns empty → public holiday → skip gracefully.

Retry logic
-----------
  Attempt 1 : triggered at 5:30 PM by cron
  Attempt 2 : +1 hour if attempt 1 fails
  Attempt 3 : +1 hour if attempt 2 fails
  After 3 failures: marks status as "fail_final" and exits.

Status tracking
---------------
  logs/price_update_status.json   — one JSON entry per calendar date
  logs/price_update_YYYY-MM-DD.log — full run log for the day

Usage
-----
  # Run manually:
  cd /Users/tewani/codebase/trading/Python
  python3 scheduler_price_update.py

  # Cron (weekdays hourly from 17:30 to 23:30, max 3 attempts enforced in script):
  30 17-23 * * 1-5 cd /Users/tewani/codebase/trading/Python && \
      /opt/anaconda3/bin/python3 scheduler_price_update.py \
      >> /Users/tewani/codebase/trading/cronlog.txt 2>&1
"""

import os
import sys
import json
import time
import traceback
from datetime import datetime, date

# ── working directory must be the Python folder so relative paths work ───────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)

import helper_angel
import trading_recommendations as tr

# ── Configuration ─────────────────────────────────────────────────────────────
MAX_RETRIES        = 3
REFERENCE_TOKEN    = "99926000"       # NIFTY — used for holiday detection
REFERENCE_EXCHANGE = "NSE"

# ── Paths ─────────────────────────────────────────────────────────────────────
LOG_DIR     = os.path.join(SCRIPT_DIR, "logs")
STATUS_FILE = os.path.join(LOG_DIR, "price_update_status.json")
os.makedirs(LOG_DIR, exist_ok=True)

today_str = date.today().strftime("%Y-%m-%d")
LOG_FILE  = os.path.join(LOG_DIR, f"price_update_{today_str}.log")


# ── Tee logger (stdout → terminal + log file) ─────────────────────────────────
class TeeLogger:
    def __init__(self, filepath):
        self._terminal = sys.__stdout__
        self._file     = open(filepath, "a", buffering=1, encoding="utf-8")

    def write(self, msg):
        self._terminal.write(msg); self._terminal.flush()
        self._file.write(msg);     self._file.flush()

    def flush(self):
        self._terminal.flush()
        self._file.flush()

    def close(self):
        try:
            self._file.close()
        except Exception:
            pass


_tee = TeeLogger(LOG_FILE)
sys.stdout = _tee
sys.stderr  = _tee


def log(msg: str, level: str = "INFO") -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] [{level:5s}] {msg}", flush=True)


# ── Status helpers ────────────────────────────────────────────────────────────
def _load_status() -> dict:
    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _save_status(data: dict) -> None:
    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)


def today_status() -> dict:
    return _load_status().get(today_str, {})


def update_today_status(**kwargs) -> None:
    all_status = _load_status()
    entry = all_status.setdefault(today_str, {})
    entry.update(kwargs)
    entry["last_updated"] = datetime.now().isoformat()
    _save_status(all_status)


# ── Holiday detection ─────────────────────────────────────────────────────────
def is_trading_day() -> bool:
    """
    Returns True if today is a market trading day.

    Logic:
      1. Fast-reject weekends.
      2. Call getMarketData(FULL) for NIFTY and read exchFeedTime.
         ONE_DAY candles are NOT available in real-time via getCandleData
         right after close — they settle later. getMarketData FULL is
         real-time and always reflects the last actual trading session.
         If exchFeedTime date == today  → confirmed trading day.
         If exchFeedTime date != today  → market did not trade today (holiday).
      3. On any API error: fail-open (assume trading day) to never miss data.
    """
    # ── 1. Weekend check ──────────────────────────────────────────────────────
    if date.today().weekday() >= 5:                      # 5=Sat, 6=Sun
        log("Today is a weekend — no market today.")
        return False

    # ── 2. Market Data FULL mode — exchFeedTime check ────────────────────────
    log("Checking trading day via NIFTY getMarketData (FULL mode)...")
    try:
        resp = helper_angel.hist_obj.getMarketData(
            "FULL", {REFERENCE_EXCHANGE: [REFERENCE_TOKEN]}
        )
        time.sleep(0.4)          # gentle on the rate limit

        fetched = (
            resp.get("data", {}).get("fetched", [])
            if resp and resp.get("status")
            else []
        )

        if not fetched:
            log("⚠️  getMarketData returned no data — assuming trading day (fail-open).", "WARN")
            return True

        exch_feed_time_str = fetched[0].get("exchFeedTime", "")
        if not exch_feed_time_str:
            log("⚠️  exchFeedTime missing — assuming trading day (fail-open).", "WARN")
            return True

        # exchFeedTime format from Angel One: "18-Jun-2026 15:29:59"
        feed_date = datetime.strptime(exch_feed_time_str, "%d-%b-%Y %H:%M:%S").date()
        today     = date.today()

        if feed_date == today:
            log(f"✅ Trading day confirmed — NIFTY exchFeedTime: {exch_feed_time_str}")
            return True
        else:
            log(f"🚫 Public holiday — NIFTY last traded on {feed_date}, not today ({today}). Skipping update.")
            return False

    except Exception as exc:
        log(f"⚠️  Holiday check raised an exception: {exc}", "WARN")
        log("   Assuming trading day (fail-open) to avoid missing data.", "WARN")
        return True


# ── Core update ───────────────────────────────────────────────────────────────
def run_price_update() -> tuple[bool, int, int]:
    """
    Calls tr.update_prices_full_mode_cache() for every ticker in cache/.
    Returns (success: bool, n_ok: int, n_fail: int).
    A run is considered successful when ≥ 80 % of tickers are updated.
    """
    log("─" * 70)
    log("Running: Update Prices — FULL Mode")
    log("─" * 70)

    cache_dir = os.path.join(SCRIPT_DIR, "cache")
    if not os.path.exists(cache_dir):
        log("❌ Cache directory not found.", "ERROR")
        return False, 0, 0

    tickers = [
        f.replace("_1440.csv", "")
        for f in os.listdir(cache_dir)
        if f.endswith("_1440.csv")
    ]

    if not tickers:
        log("⚠️  No tickers found in cache directory — nothing to update.", "WARN")
        return False, 0, 0

    log(f"Tickers to update: {len(tickers)}")

    try:
        failed = tr.update_prices_full_mode_cache(tickers)
        failed = failed or []   # guard against None return
        n_ok   = len(tickers) - len(failed)
        n_fail = len(failed)

        log(f"Result: {n_ok}/{len(tickers)} updated  |  {n_fail} failed")

        if failed:
            sample = failed[:20]
            more   = f"… and {n_fail - 20} more" if n_fail > 20 else ""
            log(f"Failed tickers: {sample}{more}", "WARN")

        success_rate = n_ok / len(tickers) if tickers else 0
        if success_rate >= 0.80:
            log(f"✅ Success (success rate: {success_rate*100:.1f}%)")
            return True, n_ok, n_fail
        else:
            log(f"❌ Too many failures — success rate {success_rate*100:.1f}% < 80%", "ERROR")
            return False, n_ok, n_fail

    except Exception as exc:
        log(f"❌ Exception during update: {exc}", "ERROR")
        log(traceback.format_exc(), "ERROR")
        return False, 0, len(tickers)


# ── Main ──────────────────────────────────────────────────────────────────────
def main() -> None:
    log("=" * 70)
    log(f"Price Update Scheduler — invoked at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log("=" * 70)

    # ── Already succeeded today? ──────────────────────────────────────────────
    ts = today_status()
    if ts.get("result") == "success":
        log(f"✅ Already completed successfully today (at {ts.get('completed_at')}). Exiting.")
        return

    if ts.get("result") == "holiday":
        log(f"📅 Already confirmed as holiday today. Exiting.")
        return

    # ── Login to Angel One ────────────────────────────────────────────────────
    log("Logging into Angel One Historical API...")
    try:
        helper_angel.login_historical()
        log("✅ Login successful.")
    except Exception as exc:
        log(f"❌ Login failed: {exc}", "ERROR")
        update_today_status(result="fail", reason="login_failed", error=str(exc))
        sys.exit(1)

    # ── Holiday / weekend check ───────────────────────────────────────────────
    if not is_trading_day():
        update_today_status(result="holiday", checked_at=datetime.now().isoformat())
        return

    # ── One attempt per cron invocation (cron fires hourly, handles retries) ──
    attempts_done = ts.get("attempts", 0)

    if attempts_done >= MAX_RETRIES:
        log(f"💀 Already exhausted all {MAX_RETRIES} attempts today. Exiting.", "ERROR")
        return

    attempt = attempts_done + 1
    log("")
    log(f"{'═'*70}")
    log(f"  ATTEMPT {attempt} / {MAX_RETRIES}   —   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"{'═'*70}")

    update_today_status(
        attempts=attempt,
        last_attempt_at=datetime.now().isoformat(),
        result="in_progress",
    )

    success, n_ok, n_fail = run_price_update()

    if success:
        log(f"")
        log(f"✅  SUCCESS on attempt {attempt}  —  {n_ok} stocks updated, {n_fail} failed.")
        update_today_status(
            result="success",
            completed_at=datetime.now().isoformat(),
            stocks_ok=n_ok,
            stocks_failed=n_fail,
        )
        return

    # ── Failed this attempt ───────────────────────────────────────────────────
    log(f"❌  FAILED on attempt {attempt}  —  {n_ok} ok, {n_fail} failed.")

    if attempt >= MAX_RETRIES:
        log(f"💀  All {MAX_RETRIES} attempts exhausted for {today_str}. Giving up.", "ERROR")
        update_today_status(
            result="fail_final",
            exhausted_at=datetime.now().isoformat(),
            stocks_ok=n_ok,
            stocks_failed=n_fail,
        )
    else:
        remaining = MAX_RETRIES - attempt
        log(f"⏰  Will retry next hour via cron ({remaining} attempt(s) remaining today).")
        update_today_status(
            result="fail",
            failed_at=datetime.now().isoformat(),
            stocks_ok=n_ok,
            stocks_failed=n_fail,
        )


if __name__ == "__main__":
    try:
        main()
    finally:
        log("Scheduler exiting.")
        _tee.close()
