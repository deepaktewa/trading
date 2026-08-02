# Trading Dashboard

A Streamlit dashboard + set of trading strategies (Fantastic, 52Wk High/Low, Envelope,
Super, Bollinger Band, SMA, RSI-20, Knoxville, 67 Ka Funda, SnR Major/Swing/Short) built
on top of Angel One historical data, with Telegram alerting and Google Sheets integration.

All commands below assume you're running from the `Python/` directory unless noted otherwise.

```bash
cd Python
```

## Setup

### Python environment

This project is run with the Anaconda Python distribution (`/opt/anaconda3/bin/python3`),
which already has `pandas`, `streamlit`, etc. installed. The system `python3` (e.g.
`/usr/bin/python3`) does **not** have these packages — use anaconda's Python, or install
the dependencies into your own environment:

```bash
pip install -r requirements.txt
```

(`requirements.txt` here is the project's actual dependency list. The `requirements.txt`
at the repo root is a full conda-environment dump and not meant to be installed as-is.)

### Credentials

Two files are required for Google Sheets features (tickers list, open positions, refresh
buttons) and are **not** tracked in git (see `.gitignore`):

- `Python/gspread-creds.json`
- `Python/gspread2.json`

Without these, Google Sheet-dependent buttons in the dashboard will show a
"Google Sheet credentials not found" error, but the rest of the dashboard still works.

Angel One API login/session handling lives in `helper_angel.py` — `angel_master.csv` and
`nse_indices.csv` (instrument/token master files) must be present in `Python/` for
historical data fetches and token lookups to work.

## Running the dashboard

```bash
streamlit run dashboard.py
```

This opens the "Fantastic Indicator Dashboard" in your browser. From the sidebar you can:

- Force Scan (recompute all signals from scratch instead of incrementally)
- Reload Sheet Data / Sync Market Data / Sync Indices Data
- Update Prices (FULL Mode)
- Clear Today's Candles (removes today's row from every cached CSV)
- Refresh All Strategies (or any individual strategy)
- Send Telegram reports
- Check current status of open positions
- Verify Cache (spot-check or full cross-check against the Angel One API)

If using the anaconda Python explicitly:

```bash
/opt/anaconda3/bin/python3 -m streamlit run dashboard.py
```

## Scheduled / background scripts

These are standalone scripts meant to be run via cron (or manually for testing).

### `scheduler_price_update.py`

Runs the "Update Prices (FULL Mode)" flow on a schedule (weekdays, with holiday detection
and automatic retries). This is the script currently wired into cron:

```bash
crontab -l
# 30 17-23 * * 1-5 cd /Users/tewani/codebase/trading/Python && /opt/anaconda3/bin/python3 scheduler_price_update.py >> /Users/tewani/codebase/trading/cronlog.txt 2>&1
```

To run it manually:

```bash
python3 scheduler_price_update.py
```

Logs go to `cronlog.txt` at the repo root when run via cron.

### `scheduler_after_market.py`

Syncs market data (stocks + indices), runs all trading strategies, and sends Telegram
notifications. Not currently in crontab — run manually or add your own cron entry:

```bash
python3 scheduler_after_market.py
```

## Useful one-off scripts

A number of standalone diagnostic/repair scripts live alongside `dashboard.py` in
`Python/` — run any of them with `python3 <script>.py`:

- `check_corruption.py`, `repair_rec_csv.py` — check/repair `cached_results/recommendations.csv`
- `clean_hl_history.py`, `run_hl_refresh.py` — 52Wk High/Low history maintenance
- `backfill_history_context.py` — backfill historical context for strategies
- `test_connections.py`, `test_tokens.py`, `test_fetch.py` — Angel One API connectivity/token checks
- `verify_fantastic.py`, `verify_bb_52w.py`, `diagnostic_fantastic.py` — strategy-specific verification

## Data layout

- `Python/cache/` — per-ticker OHLCV history, one CSV per ticker (`NSE:<SYMBOL>-EQ_1440.csv`)
- `Python/cached_results/recommendations.csv` — one row per ticker, columns per strategy signal
- `Python/cached_results/super_strategy_history.csv` — Super Strategy rally/trade history
