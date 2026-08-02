"""
MyScreener Configuration
Update SESSION_ID and CSRF_TOKEN by inspecting your browser cookies on screener.in
"""

# ── Auth Cookies ──────────────────────────────────────────────────────────────
# Open screener.in in Chrome → F12 → Application → Cookies
COOKIES = {
    "sessionid": "3ig4t215fw2txi526zse33grc2wgjqss",   # <-- update this
    "csrftoken": "6d97JXlmuEhRD8C70BVrBLOyxqfUy3sG",   # <-- update this
}

# ── URLs ──────────────────────────────────────────────────────────────────────
BASE_URL = "https://www.screener.in"

# Screener stock listing – sorted by market cap descending
# page={n}, each page has ~50 stocks
STOCK_LIST_URL = (
    "{base}/screen/raw/"
    "?sort=market+capitalization&order=desc&source_id=&"
    "query=Market+Capitalization+%3E+100%0D%0A&page={page}"
)

# Individual company page  (consolidated first, fallback standalone)
COMPANY_URL = "{base}/company/{symbol}/consolidated/"
COMPANY_STANDALONE_URL = "{base}/company/{symbol}/"

# ── Expandable-row API endpoints ──────────────────────────────────────────────
# Called by Company.showSchedule(label, section, ...) in the browser JS
SCHEDULE_API = "{base}/api/company/{company_id}/schedules/?parent={parent}&section={section}"

# Quick/custom ratios – loaded via JS after page load, requires warehouse_id
# Returns an HTML fragment of <li> elements with data-source="quick-ratio"
QUICK_RATIOS_API = "{base}/api/company/{warehouse_id}/quick_ratios/"

# Called by Company.showShareholders(classification, period, ...)
SHAREHOLDERS_API = (
    "{base}/api/company/{company_id}/shareholders/"
    "?classification={classification}&period={period}"
)

# ── Scraper Behaviour ─────────────────────────────────────────────────────────
MAX_PAGES          = 50      # pages on the listing screen (50 stocks/page = 2500 stocks max)
REQUEST_DELAY      = 1.5     # seconds between company page requests
PAGE_DELAY         = 3.0     # seconds between listing pages
SCHEDULE_DELAY     = 0.5     # seconds between expandable-row API calls
MAX_RETRIES        = 8
RETRY_DELAY        = 60      # seconds

# ── Expandable rows we want to fetch ─────────────────────────────────────────
# (label_as_on_page, section_id)
SCHEDULE_ROWS = [
    ("Sales",         "profit-loss"),
    ("Expenses",      "profit-loss"),
    ("Other Income",  "profit-loss"),
    ("Net Profit",    "profit-loss"),
    ("Sales",         "quarters"),
    ("Expenses",      "quarters"),
    ("Other Income",  "quarters"),
    ("Net Profit",    "quarters"),
]

# Shareholding categories
SHAREHOLDER_CLASSES = ["promoters", "foreign_institutions", "domestic_institutions", "government", "public"]

# ── Storage ───────────────────────────────────────────────────────────────────
DB_PATH = "screener_data.db"
