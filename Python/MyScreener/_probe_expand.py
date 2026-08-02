"""Quick check: fetch quarterly table for APS and expand all [+] rows."""
import config, scraper, parser as p
from bs4 import BeautifulSoup

session = scraper.build_session()
resp, _ = scraper.fetch_company_page("APS", session)
soup = BeautifulSoup(resp.content, "lxml")

meta = p.parse_meta(soup)
company_id = meta["company_id"]
print(f"company_id: {company_id}")

# Test quarterly section
table = p.parse_financial_section(soup, "quarters")
print(f"\nQuarterly headers ({len(table['headers'])}): {table['headers']}")
print(f"Rows: {len(table['rows'])}")

for row in table["rows"]:
    if row["expandable"]:
        parent = row["meta"]["parent"]
        print(f"\n[+] Expanding '{parent}' ...")
        payload = scraper.fetch_schedule(company_id, parent, "quarters", session)
        if payload:
            p.merge_schedule_rows(table, parent, payload)
            updated = next(r for r in table["rows"] if r["label"] == row["label"])
            print(f"    Children merged: {len(updated['children'])}")
            for child in updated["children"]:
                print(f"      {child['label']:<35} values[0:3]={child['values'][:3]}")
        else:
            print("    No payload returned")
