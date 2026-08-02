import config, scraper
from bs4 import BeautifulSoup

session = scraper.build_session()
url = f"{config.BASE_URL}/api/company/127959065/quick_ratios/"
resp = session.get(url, timeout=10)
print("Status :", resp.status_code)
print("Content-Type:", resp.headers.get("Content-Type", ""))
print("Raw (first 300):", repr(resp.text[:300]))

soup = BeautifulSoup(resp.content, "lxml")
for li in soup.find_all("li"):
    name = li.find("span", class_="name")
    nums = li.find_all("span", class_="number")
    if name:
        print(f"  {name.get_text(strip=True)!r:45} -> {[n.get_text(strip=True) for n in nums]}")
