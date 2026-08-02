"""
export.py – Export scraped data from SQLite to CSV files.

Usage
─────
  python export.py                      # export all sections for all stocks
  python export.py --symbol INFY        # export single stock
  python export.py --section quarters   # export one section for all stocks
  python export.py --flat-ratios        # export flat ratios CSV (one row per stock)
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import storage
import config


def _write_csv(path: Path, rows: list[dict], fieldnames: list[str] | None = None):
    if not rows:
        print(f"  [skip] No data for {path.name}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fn = fieldnames or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fn, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"  Wrote {len(rows)} rows → {path}")


def export_flat_ratios(out_dir: Path):
    """One CSV row per stock with all key ratios as columns."""
    stocks = storage.get_all_stocks()
    all_rows = []
    for s in stocks:
        ratios = storage.get_latest_ratios(s["company_id"])
        row = {
            "company_id": s["company_id"],
            "symbol": s["symbol"],
            "name": s["name"],
            "sector": s["sector"],
            "industry": s["industry"],
        }
        row.update(ratios)
        all_rows.append(row)

    if not all_rows:
        print("No ratios data found.")
        return

    # Union of all keys
    all_keys: list[str] = []
    seen: set[str] = set()
    for r in all_rows:
        for k in r:
            if k not in seen:
                seen.add(k)
                all_keys.append(k)

    _write_csv(out_dir / "ratios_flat.csv", all_rows, all_keys)


def export_financial_section(section: str, out_dir: Path, symbols: list[str] | None = None):
    """
    Export a financial section (e.g. 'profit-loss') as a wide CSV:
    one column per period, one row per (company, label).
    """
    stocks = storage.get_all_stocks()
    if symbols:
        stocks = [s for s in stocks if s["symbol"] in symbols]

    all_rows = []
    for s in stocks:
        data = storage.get_latest_financial_table(s["company_id"], section)
        headers = data.get("headers", [])
        for row in data.get("rows", []):
            base = {
                "company_id": s["company_id"],
                "symbol": s["symbol"],
                "name": s["name"],
                "label": row["label"],
                "expandable": row["expandable"],
            }
            for i, h in enumerate(headers):
                base[h] = row["values"][i] if i < len(row["values"]) else None
            all_rows.append(base)

            # Expanded children
            for child in row.get("children", []):
                child_base = {
                    "company_id": s["company_id"],
                    "symbol": s["symbol"],
                    "name": s["name"],
                    "label": f"  {child.get('name', child.get('label', ''))}",
                    "expandable": False,
                }
                vals = child.get("values", [])
                for i, h in enumerate(headers):
                    child_base[h] = vals[i] if i < len(vals) else None
                all_rows.append(child_base)

    safe_name = section.replace("-", "_")
    _write_csv(out_dir / f"{safe_name}.csv", all_rows)


def export_shareholding(out_dir: Path, period: str = "quarterly", symbols: list[str] | None = None):
    stocks = storage.get_all_stocks()
    if symbols:
        stocks = [s for s in stocks if s["symbol"] in symbols]

    all_rows = []
    for s in stocks:
        conn = storage.get_connection()
        row_db = conn.execute(
            "SELECT data FROM shareholding WHERE company_id=? ORDER BY scraped_at DESC LIMIT 1",
            (s["company_id"],),
        ).fetchone()
        if not row_db:
            continue
        data = json.loads(row_db["data"]).get(period, {})
        headers = data.get("headers", [])
        for row in data.get("rows", []):
            base = {
                "company_id": s["company_id"],
                "symbol": s["symbol"],
                "name": s["name"],
                "label": row["label"],
            }
            for i, h in enumerate(headers):
                base[h] = row["values"][i] if i < len(row["values"]) else None
            all_rows.append(base)

            for child in row.get("children", []):
                child_base = {
                    "company_id": s["company_id"],
                    "symbol": s["symbol"],
                    "name": s["name"],
                    "label": f"  {child.get('name', '')}",
                }
                vals = child.get("values", [])
                for i, h in enumerate(headers):
                    child_base[h] = vals[i] if i < len(vals) else None
                all_rows.append(child_base)

    _write_csv(out_dir / f"shareholding_{period}.csv", all_rows)


def main():
    ap = argparse.ArgumentParser(description="Export MyScreener SQLite data to CSV")
    ap.add_argument("--symbol",      type=str, nargs="*", help="Filter by symbol(s)")
    ap.add_argument("--section",     type=str,
                    choices=["quarters", "profit-loss", "balance-sheet", "cash-flow", "ratios", "all"],
                    default="all", help="Which financial section to export")
    ap.add_argument("--flat-ratios", action="store_true", help="Export flat ratios CSV")
    ap.add_argument("--out",         type=str, default="exports", help="Output directory")
    ap.add_argument("--db",          type=str, default=config.DB_PATH)
    args = ap.parse_args()

    config.DB_PATH = args.db
    out_dir = Path(args.out)
    symbols = [s.upper() for s in args.symbol] if args.symbol else None

    print(f"Exporting to: {out_dir.resolve()}")

    if args.flat_ratios:
        export_flat_ratios(out_dir)
        return

    sections = (
        ["quarters", "profit-loss", "balance-sheet", "cash-flow", "ratios"]
        if args.section == "all"
        else [args.section]
    )

    for section in sections:
        print(f"  Exporting section: {section}")
        export_financial_section(section, out_dir, symbols)

    print("  Exporting shareholding (quarterly) …")
    export_shareholding(out_dir, "quarterly", symbols)
    print("  Exporting shareholding (yearly) …")
    export_shareholding(out_dir, "yearly", symbols)

    if args.section == "all":
        print("  Exporting flat ratios …")
        export_flat_ratios(out_dir)

    print("Done.")


if __name__ == "__main__":
    main()
