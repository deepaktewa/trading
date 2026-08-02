"""
main.py – MyScreener entry point.

Usage
─────
  python main.py                # scrape all stocks up to MAX_PAGES
  python main.py --pages 5      # scrape only 5 listing pages (~250 stocks)
  python main.py --symbol INFY  # scrape a single symbol
  python main.py --resume       # skip already-scraped symbols
  python main.py --stats        # print DB stats and exit

Flow
────
  1. Fetch stock listing pages → collect (symbol, name) pairs
  2. For each symbol:
       a. Fetch company page (consolidated or standalone)
       b. Parse meta, ratios, 5 financial tables, shareholding
       c. Fetch expandable rows (+) via screener API
       d. Merge children into table data and save everything to SQLite
  3. Respect rate limits (REQUEST_DELAY between companies)
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from typing import Optional

from bs4 import BeautifulSoup

import config
import parser as p
import scraper
import storage

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("screener_scrape.log", encoding="utf-8"),
    ],
)
log = logging.getLogger("main")

# ── Section IDs to scrape ─────────────────────────────────────────────────────
FINANCIAL_SECTIONS = ["quarters", "profit-loss", "balance-sheet", "cash-flow", "ratios"]


# ── Per-company scrape ────────────────────────────────────────────────────────

def scrape_company(symbol: str, session) -> bool:
    """
    Fully scrape one company and persist to DB.
    Returns True on success, False on failure.
    """
    storage.log_start(symbol)
    log.info("  → Fetching company page: %s", symbol)

    resp, is_consolidated = scraper.fetch_company_page(symbol, session)
    if resp is None:
        msg = f"Could not fetch page for {symbol}"
        log.warning(msg)
        storage.log_error(symbol, msg)
        return False

    soup = BeautifulSoup(resp.content, "lxml")

    # ── Meta ──────────────────────────────────────────────────────────────────
    meta = p.parse_meta(soup)
    if not meta.get("company_id"):
        msg = f"Could not extract company_id for {symbol}"
        log.warning(msg)
        storage.log_error(symbol, msg)
        return False

    company_id = meta["company_id"]
    log.info("     company_id=%s  name=%s  sector=%s", company_id, meta["name"], meta["sector"])
    storage.upsert_stock(meta)

    # ── Key Ratios ────────────────────────────────────────────────────────────
    ratios = p.parse_ratios(soup)

    # Quick/custom ratios are JS-loaded; fetch via the warehouse_id API
    warehouse_id = meta.get("warehouse_id")
    if warehouse_id:
        qr_resp = scraper.fetch_quick_ratios(warehouse_id, session)
        if qr_resp and qr_resp.status_code == 200:
            quick_ratios = p.parse_quick_ratios(qr_resp.text)
            ratios.update(quick_ratios)
            log.debug("     Merged %d quick ratios.", len(quick_ratios))

    storage.save_ratios(company_id, ratios)
    log.debug("     Saved %d ratios.", len(ratios))

    # ── Financial Tables ──────────────────────────────────────────────────────
    for section_id in FINANCIAL_SECTIONS:
        table_data = p.parse_financial_section(soup, section_id)
        if not table_data["rows"]:
            log.debug("     Section '%s' empty – skipping.", section_id)
            continue

        # Fetch expandable rows (+) for this section
        expandable_rows = [
            row for row in table_data["rows"]
            if row["expandable"] and row["meta"].get("section") == section_id
        ]
        for row in expandable_rows:
            parent = row["meta"]["parent"]
            log.debug("       Fetching schedule: parent='%s' section='%s'", parent, section_id)
            payload = scraper.fetch_schedule(company_id, parent, section_id, session)
            if payload:
                p.merge_schedule_rows(table_data, parent, payload)

        storage.save_financial_table(company_id, section_id, table_data)
        log.debug("     Saved section '%s' (%d rows).", section_id, len(table_data["rows"]))

    # ── Shareholding ──────────────────────────────────────────────────────────
    shp_data = p.parse_shareholding(soup)

    for period in ("quarterly", "yearly"):
        for row in shp_data.get(period, {}).get("rows", []):
            if not row["expandable"]:
                continue
            classification = row["meta"].get("classification", "")
            log.debug("       Fetching shareholders: %s/%s", classification, period)
            payload = scraper.fetch_shareholders(company_id, classification, period, session)
            if payload:
                p.merge_shareholder_rows(shp_data, classification, period, payload)

    storage.save_shareholding(company_id, shp_data)
    log.debug("     Saved shareholding.")

    storage.log_done(symbol)
    return True


# ── Collect stock list ────────────────────────────────────────────────────────

def collect_symbols(pages: int, session) -> list[dict]:
    """
    Scrape *pages* listing pages and return deduplicated list of
    {"symbol": ..., "name": ..., "href": ...}.
    """
    seen: set[str] = set()
    stocks: list[dict] = []

    for page_no in range(1, pages + 1):
        log.info("Fetching listing page %d / %d …", page_no, pages)
        resp = scraper.fetch_listing_page(page_no, session)
        if resp is None:
            log.warning("  Listing page %d failed – stopping collection.", page_no)
            break

        soup = BeautifulSoup(resp.content, "lxml")
        page_stocks = p.parse_stock_listing(soup)

        if not page_stocks:
            log.info("  No stocks found on page %d – stopping.", page_no)
            break

        for s in page_stocks:
            if s["symbol"] not in seen:
                seen.add(s["symbol"])
                stocks.append(s)

        log.info("  Found %d stocks on page %d (total so far: %d).", len(page_stocks), page_no, len(stocks))
        time.sleep(config.PAGE_DELAY)

    return stocks


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="MyScreener – scrape screener.in")
    ap.add_argument("--pages",  type=int, default=config.MAX_PAGES,
                    help=f"Number of listing pages to scrape (default: {config.MAX_PAGES}, ~50 stocks/page)")
    ap.add_argument("--symbol", type=str, default=None,
                    help="Scrape a single symbol (e.g. INFY)")
    ap.add_argument("--resume", action="store_true",
                    help="Skip symbols already marked 'done' in the DB")
    ap.add_argument("--stats",  action="store_true",
                    help="Print DB scrape statistics and exit")
    ap.add_argument("--db",     type=str, default=config.DB_PATH,
                    help="Path to SQLite database file")
    args = ap.parse_args()

    # Allow overriding DB path
    config.DB_PATH = args.db

    # ── Stats only ────────────────────────────────────────────────────────────
    if args.stats:
        stats = storage.get_scrape_stats()
        total = storage.get_all_stocks()
        print(f"\n{'='*40}")
        print(f"  Stocks in DB   : {len(total)}")
        for status, cnt in sorted(stats.items()):
            print(f"  {status:<14} : {cnt}")
        print(f"{'='*40}\n")
        return

    session = scraper.build_session()

    # ── Single symbol mode ────────────────────────────────────────────────────
    if args.symbol:
        symbols_to_scrape = [{"symbol": args.symbol.upper(), "name": ""}]
    else:
        # Collect full list from listing pages
        symbols_to_scrape = collect_symbols(args.pages, session)
        log.info("Total unique symbols collected: %d", len(symbols_to_scrape))

    # ── Resume filter ─────────────────────────────────────────────────────────
    if args.resume:
        done = storage.get_done_symbols()
        before = len(symbols_to_scrape)
        symbols_to_scrape = [s for s in symbols_to_scrape if s["symbol"] not in done]
        log.info("Resume mode: skipping %d already-done symbols (%d remaining).",
                 before - len(symbols_to_scrape), len(symbols_to_scrape))

    # ── Scrape loop ───────────────────────────────────────────────────────────
    total = len(symbols_to_scrape)
    success = error = 0

    for idx, stock in enumerate(symbols_to_scrape, start=1):
        symbol = stock["symbol"]
        log.info("[%d/%d] Scraping %s …", idx, total, symbol)

        try:
            ok = scrape_company(symbol, session)
            if ok:
                success += 1
            else:
                error += 1
        except Exception as exc:
            log.exception("Unexpected error scraping %s: %s", symbol, exc)
            storage.log_error(symbol, str(exc))
            error += 1

        if idx < total:
            time.sleep(config.REQUEST_DELAY)

    log.info("═" * 60)
    log.info("Done.  Success: %d  |  Errors: %d  |  Total: %d", success, error, total)
    log.info("Database: %s", config.DB_PATH)
    log.info("═" * 60)


if __name__ == "__main__":
    main()
