"""
delete_stock.py – Remove all data for one or more stocks from the SQLite DB.

Usage
─────
  python delete_stock.py APS               # delete by symbol
  python delete_stock.py APS INFY TCS      # delete multiple symbols
  python delete_stock.py --all             # wipe entire database (asks for confirmation)
  python delete_stock.py APS --dry-run     # show what would be deleted, don't delete

What gets deleted
─────────────────
  stocks            – master row
  ratios            – all ratio snapshots
  financial_tables  – all sections (quarters, P&L, balance-sheet, cash-flow, ratios)
  shareholding      – all snapshots
  scrape_log        – status entry
"""

from __future__ import annotations

import sys
import sqlite3
import logging

import config
import storage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("delete_stock")

SEP = "=" * 60


def get_stock_info(conn: sqlite3.Connection, symbol: str) -> dict | None:
    """Return the stock row for a symbol, or None if not in DB."""
    row = conn.execute(
        "SELECT * FROM stocks WHERE symbol = ?", (symbol.upper(),)
    ).fetchone()
    return dict(row) if row else None


def count_rows(conn: sqlite3.Connection, company_id: int) -> dict:
    """Count how many rows exist per table for a given company_id."""
    return {
        "ratios":           conn.execute("SELECT COUNT(*) FROM ratios           WHERE company_id=?", (company_id,)).fetchone()[0],
        "financial_tables": conn.execute("SELECT COUNT(*) FROM financial_tables WHERE company_id=?", (company_id,)).fetchone()[0],
        "shareholding":     conn.execute("SELECT COUNT(*) FROM shareholding     WHERE company_id=?", (company_id,)).fetchone()[0],
    }


def delete_one(symbol: str, dry_run: bool = False) -> bool:
    """
    Delete all data for *symbol*.
    Returns True if the symbol was found and (would be) deleted.
    """
    conn = storage.get_connection()
    symbol = symbol.upper()

    stock = get_stock_info(conn, symbol)
    if not stock:
        # Check scrape_log even if stocks row missing
        log_row = conn.execute(
            "SELECT * FROM scrape_log WHERE symbol=?", (symbol,)
        ).fetchone()
        if not log_row:
            print(f"  [{symbol}] ✗ Not found in database – nothing to delete.")
            return False
        # Only in scrape_log (failed scrape, no stock row)
        print(f"  [{symbol}] Found only in scrape_log (status={dict(log_row)['status']})")
        if not dry_run:
            conn.execute("DELETE FROM scrape_log WHERE symbol=?", (symbol,))
            conn.commit()
            print(f"  [{symbol}] ✓ Removed from scrape_log.")
        else:
            print(f"  [{symbol}] [DRY RUN] Would remove scrape_log entry.")
        return True

    company_id = stock["company_id"]
    counts = count_rows(conn, company_id)

    print(f"\n  [{symbol}]  company_id={company_id}  name={stock.get('name','?')}")
    print(f"  {'Table':<20} {'Rows to delete':>15}")
    print(f"  {'-'*36}")
    print(f"  {'stocks':<20} {'1':>15}")
    for table, cnt in counts.items():
        print(f"  {table:<20} {cnt:>15}")
    print(f"  {'scrape_log':<20} {'1':>15}")

    if dry_run:
        print(f"\n  [DRY RUN] Nothing deleted for {symbol}.")
        return True

    # Perform deletion (child rows first, then master)
    conn.execute("DELETE FROM ratios           WHERE company_id=?", (company_id,))
    conn.execute("DELETE FROM financial_tables WHERE company_id=?", (company_id,))
    conn.execute("DELETE FROM shareholding     WHERE company_id=?", (company_id,))
    conn.execute("DELETE FROM stocks           WHERE company_id=?", (company_id,))
    conn.execute("DELETE FROM scrape_log       WHERE symbol=?",     (symbol,))
    conn.commit()

    print(f"\n  ✓ [{symbol}] All data deleted from database.")
    return True


def delete_all(dry_run: bool = False):
    """Wipe every table in the database."""
    conn = storage.get_connection()

    counts = {
        "stocks":           conn.execute("SELECT COUNT(*) FROM stocks").fetchone()[0],
        "ratios":           conn.execute("SELECT COUNT(*) FROM ratios").fetchone()[0],
        "financial_tables": conn.execute("SELECT COUNT(*) FROM financial_tables").fetchone()[0],
        "shareholding":     conn.execute("SELECT COUNT(*) FROM shareholding").fetchone()[0],
        "scrape_log":       conn.execute("SELECT COUNT(*) FROM scrape_log").fetchone()[0],
    }

    print(f"\n  {'Table':<20} {'Rows':>10}")
    print(f"  {'-'*32}")
    total = 0
    for table, cnt in counts.items():
        print(f"  {table:<20} {cnt:>10}")
        total += cnt
    print(f"  {'-'*32}")
    print(f"  {'TOTAL':<20} {total:>10}")

    if dry_run:
        print("\n  [DRY RUN] Nothing deleted.")
        return

    answer = input("\n  ⚠️  Type YES to delete ALL data: ").strip()
    if answer != "YES":
        print("  Aborted.")
        return

    for table in ["ratios", "financial_tables", "shareholding", "scrape_log", "stocks"]:
        conn.execute(f"DELETE FROM {table}")
    conn.commit()
    print("\n  ✓ Database wiped completely.")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(0)

    dry_run = "--dry-run" in args
    args = [a for a in args if a != "--dry-run"]

    print(f"\n{SEP}")
    print(f"  MyScreener – Delete Stock Data")
    print(f"  DB: {config.DB_PATH}")
    if dry_run:
        print(f"  Mode: DRY RUN (no changes will be made)")
    print(SEP)

    if "--all" in args:
        print("\n  Deleting ALL stocks from database …")
        delete_all(dry_run=dry_run)
        return

    symbols = [a.upper() for a in args if not a.startswith("--")]
    if not symbols:
        print("  No symbols provided. Use: python delete_stock.py SYMBOL1 SYMBOL2 ...")
        sys.exit(1)

    deleted = 0
    for symbol in symbols:
        if delete_one(symbol, dry_run=dry_run):
            deleted += 1

    print(f"\n{SEP}")
    if dry_run:
        print(f"  DRY RUN complete. {deleted}/{len(symbols)} symbol(s) found.")
    else:
        print(f"  Done. {deleted}/{len(symbols)} symbol(s) deleted.")
    print(SEP)


if __name__ == "__main__":
    main()
