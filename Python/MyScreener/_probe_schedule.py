import config, scraper, json

session = scraper.build_session()
company_id = "1284629"   # APS

for parent, section in [("Sales", "quarters"), ("Expenses", "quarters"), ("Other Income", "quarters"), ("Net Profit", "profit-loss")]:
    url = config.SCHEDULE_API.format(
        base=config.BASE_URL,
        company_id=company_id,
        parent=parent,
        section=section,
    )
    resp = session.get(url, timeout=15)
    print(f"\n[{section}] parent='{parent}'  status={resp.status_code}")
    try:
        data = resp.json()
        print(f"  type={type(data).__name__}")
        if isinstance(data, dict):
            for k, v in data.items():
                sample = v[:2] if isinstance(v, list) else v
                print(f"  key={k!r:40}  val_type={type(v).__name__}  sample={sample}")
        elif isinstance(data, list):
            print(f"  list length={len(data)}  first item={data[0] if data else None}")
    except Exception as e:
        print(f"  JSON error: {e}  raw={resp.text[:200]}")
