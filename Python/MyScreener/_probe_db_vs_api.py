"""
Probe: Compare what's stored in DB for a stock's expanded rows
vs what the schedule API actually returns.
Run: conda run -n myscreener python _probe_db_vs_api.py SYMBOL
"""
import sys, json
import config, scraper, storage, parser as p
from bs4 import BeautifulSoup

symbol = sys.argv[1].upper() if len(sys.argv) > 1 else "DIVISLAB"
section = sys.argv[2] if len(sys.argv) > 2 else "quarters"

conn = storage.get_connection()
stock = conn.execute("SELECT * FROM stocks WHERE symbol=?", (symbol,)).fetchone()
if not stock:
    print(f"{symbol} not in DB")
    sys.exit(1)

company_id = stock["company_id"]
print(f"\n{symbol}  company_id={company_id}\n")

# ── What's stored in DB ───────────────────────────────────────────────────────
row = conn.execute(
    "SELECT data FROM financial_tables WHERE company_id=? AND section=? ORDER BY scraped_at DESC LIMIT 1",
    (company_id, section)
).fetchone()

if not row:
    print(f"No {section} data in DB")
    sys.exit(1)

td = json.loads(row["data"])
headers = td["headers"]
print(f"Stored headers ({len(headers)}): {headers}\n")

for r in td["rows"]:
    label = r.get("label","").replace(" +","").strip()
    children = r.get("children",[])
    if children:
        print(f"Parent: '{label}'  ({len(children)} children)")
        for child in children:
            vals = child.get("values",[])
            print(f"  Child: '{child.get('label','')}' -> {vals}")

# ── What the live API returns ─────────────────────────────────────────────────
print("\n" + "="*60)
print("Live API response for expandable rows:\n")
session = scraper.build_session()

for r in td["rows"]:
    if not r.get("expandable"):
        continue
    parent = r["meta"].get("parent","")
    url = config.SCHEDULE_API.format(
        base=config.BASE_URL,
        company_id=company_id,
        parent=parent,
        section=section,
    )
    resp = session.get(url, timeout=15)
    try:
        payload = resp.json()
    except Exception:
        print(f"  [{parent}] non-JSON response")
        continue

    print(f"Parent: '{parent}'")
    for child_label, period_map in (payload.items() if isinstance(payload, dict) else []):
        print(f"  Child: '{child_label}'")
        print(f"    API keys ({len(period_map)}): {list(period_map.keys())[:6]} ...")
        # Check alignment with stored headers
        aligned = [str(period_map.get(h, "MISSING")) for h in headers]
        print(f"    Aligned to headers: {aligned}")
        mismatches = [h for h in headers if h not in period_map]
        if mismatches:
            print(f"    ⚠️  Headers NOT found in API keys: {mismatches}")
        else:
            print(f"    ✅ All headers found in API keys")
    print()
