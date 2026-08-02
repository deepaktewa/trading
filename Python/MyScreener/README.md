# MyScreener

Scrapes **all financial data** from [screener.in](https://www.screener.in) for 1000+ Indian stocks and stores everything in a local SQLite database.

## What it collects

| Section | Expandable rows (+) |
|---|---|
| Key Ratios (top card + custom quick-ratios) | – |
| Quarterly Results | ✅ Sales, Expenses, Other Income, Net Profit |
| Profit & Loss | ✅ Same rows |
| Balance Sheet | – |
| Cash Flow | – |
| Ratios table | – |
| Shareholding Pattern (quarterly + yearly) | ✅ Promoters, FIIs, DIIs, Govt, Public |

---

## Setup

```bash
cd MyScreener
pip install -r requirements.txt
```

### Update your session cookies

1. Open screener.in in Chrome and log in.
2. Press **F12 → Application → Cookies → https://www.screener.in**
3. Copy `sessionid` and `csrftoken` into `config.py`:

```python
COOKIES = {
    "sessionid": "YOUR_SESSION_ID",
    "csrftoken": "YOUR_CSRF_TOKEN",
}
```

Cookies expire periodically — update them if you start getting 403 errors.

---

## Usage

```bash
# Scrape all stocks (up to MAX_PAGES × 50 stocks)
python main.py

# Scrape only 5 listing pages (~250 stocks)
python main.py --pages 5

# Scrape a single stock
python main.py --symbol DIVISLAB

# Resume an interrupted run (skips already-done stocks)
python main.py --resume

# Print database statistics
python main.py --stats
```

---

## Export to CSV

```bash
# Export everything to ./exports/
python export.py

# Export only profit-loss for all stocks
python export.py --section profit-loss

# Export flat ratios table (one row per stock)
python export.py --flat-ratios

# Export specific symbols
python export.py --symbol INFY TCS WIPRO
```

---

## Database Schema

```
screener_data.db
├── stocks              – master list (company_id, symbol, name, sector, industry)
├── ratios              – key ratios as JSON, one row per scrape
├── financial_tables    – all 5 tables as JSON, keyed by (company_id, section)
├── shareholding        – quarterly + yearly shareholding as JSON
└── scrape_log          – progress tracking (pending / in_progress / done / error)
```

---

## Configuration (`config.py`)

| Setting | Default | Description |
|---|---|---|
| `MAX_PAGES` | 50 | Listing pages (50 stocks each = 2500 max) |
| `REQUEST_DELAY` | 1.5 s | Delay between company page requests |
| `PAGE_DELAY` | 3.0 s | Delay between listing pages |
| `SCHEDULE_DELAY` | 0.5 s | Delay between expandable-row API calls |
| `MAX_RETRIES` | 8 | Retry attempts on failure |
| `RETRY_DELAY` | 60 s | Wait time before retry |

---

## Project Structure

```
MyScreener/
├── config.py       – cookies, URLs, tunable settings
├── scraper.py      – HTTP session, retry logic, API calls
├── parser.py       – BeautifulSoup HTML parsers for all 8 sections
├── storage.py      – SQLite read/write helpers
├── main.py         – orchestration entry point
├── export.py       – export SQLite → CSV
└── requirements.txt
```
conda run -n myscreener streamlit run app.py --server.port 8502