"""
test_single_stock.py – Scrape ONE stock and print every section to the console.

Usage
─────
  # From within the MyScreener/ directory:
  python test_single_stock.py              # defaults to DIVISLAB, print only
  python test_single_stock.py INFY         # any NSE/BSE symbol
  python test_single_stock.py APS --save   # scrape + save to SQLite DB
  python test_single_stock.py TATAMOTORS --standalone   # force standalone view

Output
──────
  Prints a human-readable summary of every section that was parsed.
  With --save, all data is also persisted to the SQLite database (config.DB_PATH).
"""

from __future__ import annotations

import sys
import logging

from bs4 import BeautifulSoup

import config
import scraper
import parser as p
import storage

# ── Basic logging to stdout ───────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("test")

# ── Helpers ───────────────────────────────────────────────────────────────────
SEP  = "=" * 70
SEP2 = "-" * 70

def section_header(title: str):
    print(f"\n{SEP}")
    print(f"  {title}")
    print(SEP)


def print_table(table_data: dict):
    """Pretty-print a financial table dict."""
    headers = table_data.get("headers", [])
    rows    = table_data.get("rows", [])

    if not rows:
        print("  (empty – nothing was parsed)")
        return

    # Print column headers
    col_w = 28
    val_w = 10
    header_line = f"  {'Row':<{col_w}}" + "".join(f"{h:>{val_w}}" for h in headers)
    print(header_line)
    print(f"  {SEP2}")

    for row in rows:
        label   = row.get("label", "")
        values  = row.get("values", [])
        exp_tag = " [+]" if row.get("expandable") else ""
        line    = f"  {(label + exp_tag):<{col_w}}" + "".join(f"{str(v):>{val_w}}" for v in values)
        print(line)

        # Print children (expanded rows) if present
        for child in row.get("children", []):
            c_label  = "    └─ " + child.get("label", "")
            c_values = child.get("values", [])
            c_line   = f"  {c_label:<{col_w}}" + "".join(f"{str(v):>{val_w}}" for v in c_values)
            print(c_line)


# ── Main test function ────────────────────────────────────────────────────────

def test_stock(symbol: str, force_standalone: bool = False, save: bool = False):
    print(f"\n{'#'*70}")
    print(f"  MyScreener – Single Stock Test")
    print(f"  Symbol : {symbol}")
    print(f"  Mode   : {'standalone' if force_standalone else 'consolidated (with standalone fallback)'}")
    print(f"  Save   : {'YES → ' + config.DB_PATH if save else 'NO (print only)'}")
    print(f"{'#'*70}")

    # ── Build session ─────────────────────────────────────────────────────────
    session = scraper.build_session()
    log.info("Session built. Fetching company page …")

    # ── Fetch HTML ────────────────────────────────────────────────────────────
    mode = "standalone" if force_standalone else "auto"
    resp, is_consolidated = scraper.fetch_company_page(symbol, session, mode=mode)

    if resp is None:
        print(f"\n[ERROR] Could not fetch page for {symbol}. Check your cookies in config.py.\n")
        sys.exit(1)

    print(f"\n  HTTP Status     : {resp.status_code}")
    print(f"  Consolidated    : {is_consolidated}")
    print(f"  Response size   : {len(resp.content):,} bytes")

    soup = BeautifulSoup(resp.content, "lxml")

    # ═══════════════════════════════════════════════════════════════════════════
    # 1. META
    # ═══════════════════════════════════════════════════════════════════════════
    section_header("1. META / COMPANY INFO")
    meta = p.parse_meta(soup)
    meta["is_consolidated"] = is_consolidated
    for k, v in meta.items():
        print(f"  {k:<22}: {v}")

    company_id = meta.get("company_id")
    if not company_id:
        print("\n[ERROR] company_id not found. The parser may need updating or cookies are invalid.\n")
        sys.exit(1)

    if save:
        storage.upsert_stock(meta)
        storage.log_start(symbol)
        print(f"  💾 Saved to stocks table  (company_id={company_id})")

    # ═══════════════════════════════════════════════════════════════════════════
    # 2. KEY RATIOS  (default from HTML + quick ratios from API)
    # ═══════════════════════════════════════════════════════════════════════════
    section_header("2. KEY RATIOS  (default + custom quick-ratios via API)")

    # Default ratios (in initial HTML)
    ratios = p.parse_ratios(soup)

    # Quick/custom ratios (JS-loaded, need warehouse_id)
    warehouse_id = meta.get("warehouse_id")
    quick_ratios = {}
    if warehouse_id:
        log.info("     Fetching quick ratios for warehouse_id=%s …", warehouse_id)
        qr_resp = scraper.fetch_quick_ratios(warehouse_id, session)
        if qr_resp and qr_resp.status_code == 200:
            quick_ratios = p.parse_quick_ratios(qr_resp.text)
            log.info("     Got %d quick ratios from API.", len(quick_ratios))
        else:
            log.warning("     Quick ratios API returned nothing.")

    # Merge: quick ratios extend/override the default set
    all_ratios = {**ratios, **quick_ratios}

    if all_ratios:
        print(f"\n  {'Ratio':<42} Value")
        print(f"  {'-'*42} {'-'*15}")
        for name, value in all_ratios.items():
            src = "(quick)" if name in quick_ratios else "(default)"
            print(f"  {name:<42} {str(value):<15}  {src}")
    else:
        print("  (no ratios parsed)")

    ratios = all_ratios   # use merged set for summary count later

    if save:
        storage.save_ratios(company_id, ratios)
        print(f"  💾 Saved {len(ratios)} ratios to DB")

    # ═══════════════════════════════════════════════════════════════════════════
    # 3–7. FINANCIAL TABLES  (with expandable + rows)
    # ═══════════════════════════════════════════════════════════════════════════
    SECTIONS = [
        ("quarters",      "3. QUARTERLY RESULTS"),
        ("profit-loss",   "4. PROFIT & LOSS"),
        ("balance-sheet", "5. BALANCE SHEET"),
        ("cash-flow",     "6. CASH FLOWS"),
        ("ratios",        "7. RATIOS TABLE"),
    ]

    for section_id, title in SECTIONS:
        section_header(title)
        table_data = p.parse_financial_section(soup, section_id)
        headers = table_data.get("headers", [])
        rows    = table_data.get("rows", [])
        print(f"  Periods/columns : {len(headers)}")
        print(f"  Rows parsed     : {len(rows)}")

        expandable_rows = [r for r in rows if r.get("expandable")]
        print(f"  Expandable [+]  : {len(expandable_rows)}")

        if not rows:
            print("  (no data parsed for this section)")
            continue

        # Print the base table
        print_table(table_data)

        # Fetch and display each expandable row
        if expandable_rows:
            print(f"\n  --- Fetching expandable [+] rows for '{section_id}' ---")
            for row in expandable_rows:
                parent = row["meta"].get("parent", "")
                print(f"\n  [+] Expanding: '{parent}'")
                payload = scraper.fetch_schedule(company_id, parent, section_id, session)
                if payload is None:
                    print("      → API returned nothing")
                    continue
                # Merge children into table_data in-place
                p.merge_schedule_rows(table_data, parent, payload)
                # row is the same dict object — children are now set on it directly
                children = row.get("children", [])
                if children:
                    col_w, val_w = 35, 10
                    print(f"      → {len(children)} child row(s):")
                    # Print header line aligned with values
                    hdr_line = f"      {'':>{col_w}}" + "".join(f"{h:>{val_w}}" for h in headers)
                    print(hdr_line)
                    for child in children:
                        c_vals = child.get("values", [])
                        line = f"      {'  └─ ' + child.get('label',''):<{col_w}}" + \
                               "".join(f"{str(v):>{val_w}}" for v in c_vals)
                        print(line)
                else:
                    print("      → payload received but merge found no matching row")
                    print(f"         payload keys : {list(payload.keys()) if isinstance(payload, dict) else type(payload)}")
                    print(f"         row label    : {row['label']!r}")
                    print(f"         row meta     : {row['meta']}")

        if save:
            storage.save_financial_table(company_id, section_id, table_data)
            exp_count = sum(len(r.get("children", [])) for r in rows)
            print(f"  💾 Saved '{section_id}' to DB  ({len(rows)} rows, {exp_count} expanded children)")

    # ═══════════════════════════════════════════════════════════════════════════
    # 8. SHAREHOLDING PATTERN
    # ═══════════════════════════════════════════════════════════════════════════
    section_header("8. SHAREHOLDING PATTERN")
    shp_data = p.parse_shareholding(soup)

    for period in ("quarterly", "yearly"):
        sub = shp_data.get(period, {})
        rows = sub.get("rows", [])
        headers = sub.get("headers", [])
        print(f"\n  Period: {period}  |  Columns: {len(headers)}  |  Rows: {len(rows)}")
        if rows:
            print_table(sub)

        expandable_sh = [r for r in rows if r.get("expandable")]
        if expandable_sh:
            print(f"\n  --- Fetching expandable [+] shareholder rows ({period}) ---")
            for row in expandable_sh:
                classification = row["meta"].get("classification", "")
                print(f"\n  [+] Expanding: '{classification}'")
                payload = scraper.fetch_shareholders(company_id, classification, period, session)
                if payload is None:
                    print("      → API returned nothing")
                    continue
                p.merge_shareholder_rows(shp_data, classification, period, payload)
                updated = next(
                    (r for r in shp_data[period]["rows"] if r["label"] == row["label"]), None
                )
                if updated and updated.get("children"):
                    print(f"      → {len(updated['children'])} child rows:")
                    for child in updated["children"]:
                        print(f"           {child.get('label','')}")
                else:
                    print("      → payload received but no children merged")

    if save:
        storage.save_shareholding(company_id, shp_data)
        print(f"  💾 Saved shareholding to DB")

    # ═══════════════════════════════════════════════════════════════════════════
    # Summary
    # ═══════════════════════════════════════════════════════════════════════════
    section_header("SUMMARY")
    print(f"  Symbol          : {symbol}")
    print(f"  Company ID      : {company_id}")
    print(f"  Name            : {meta.get('name', '–')}")
    print(f"  Sector          : {meta.get('sector', '–')}")
    print(f"  Ratios count    : {len(ratios)}")
    for section_id, title in SECTIONS:
        table = p.parse_financial_section(soup, section_id)
        print(f"  {section_id:<16} rows: {len(table.get('rows', []))}")

    if save:
        storage.log_done(symbol)
        print(f"\n  💾 All data saved to: {config.DB_PATH}")
        print(f"  💾 scrape_log status → done")

    print(f"\n  ✓ Test complete for {symbol}\n")


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    symbol     = sys.argv[1].upper() if len(sys.argv) > 1 else "DIVISLAB"
    standalone = "--standalone" in sys.argv
    save       = "--save" in sys.argv
    test_stock(symbol, force_standalone=standalone, save=save)
