import config, scraper, parser as p
from bs4 import BeautifulSoup

session = scraper.build_session()
resp, _ = scraper.fetch_company_page("APS", session)
soup = BeautifulSoup(resp.content, "lxml")

meta = p.parse_meta(soup)
company_id = meta["company_id"]

table = p.parse_financial_section(soup, "quarters")

print("Expandable rows and their meta:")
for row in table["rows"]:
    if row["expandable"]:
        print(f"  label={row['label']!r}  meta={row['meta']}")

# Try one expand manually
parent_label = "Sales"
print(f"\nFetching schedule for parent='{parent_label}' section='quarters'")
payload = scraper.fetch_schedule(company_id, parent_label, "quarters", session)
print(f"payload type={type(payload)}  keys={list(payload.keys()) if isinstance(payload, dict) else payload}")

# Run merge and check
p.merge_schedule_rows(table, parent_label, payload)
for row in table["rows"]:
    if row["label"] == "Sales":
        print(f"\nAfter merge - row label={row['label']!r}  children count={len(row['children'])}")
        for c in row["children"]:
            print(f"  child: {c['label']!r}  values={c['values'][:3]}")
