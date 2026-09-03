"""
MyScreener Configuration
Update SESSION_ID and CSRF_TOKEN by inspecting your browser cookies on screener.in
"""

from pathlib import Path
from dotenv import load_dotenv

# Loads secrets (e.g. ANTHROPIC_API_KEY) from a local .env file into the
# environment. Copy .env.example -> .env and fill in your key; .env is
# gitignored and never committed. Does nothing if .env doesn't exist.
load_dotenv(Path(__file__).parent / ".env")

# ── Auth Cookies ──────────────────────────────────────────────────────────────
# Open screener.in in Chrome → F12 → Application → Cookies
COOKIES = {
    "sessionid": "5p6pa8wy774lf23oa3vf2n598hykvyse",   # <-- update this
    "csrftoken": "nuvwQtlQ1CVGfPQ3e7pVWmqs11SqsO1Q",   # <-- update this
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

# "Read More" modal (About + Key Points wiki commentary). Triggered by the
# Read More button's data-url attribute. Requires an authenticated (logged-in)
# session — screener.in redirects anonymous/expired sessions to /register/.
COMMENTARY_API = "{base}/wiki/company/{company_id}/commentary/v2/"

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

# ── AI Analyser (OpenAI) ─────────────────────────────────────────────────────
# Requires OPENAI_API_KEY. Copy .env.example to .env in this folder and
# fill in your key (get one at https://platform.openai.com/api-keys) — .env is
# gitignored and loaded automatically at the top of this file. Never hardcode
# the key here.
OPENAI_MODEL = "gpt-4o-mini"

# Predetermined questions run automatically for every stock on the
# "🤖 AI Analyser" screen, in addition to any ad-hoc question you type there.
# Empty by default — add your own, e.g.:
#   ANALYSER_QUESTIONS = [
#       "What is the company's competitive moat?",
#       "What are the key risks mentioned in the annual report?",
#   ]
ANALYSER_QUESTIONS: list[str] = [
    # Companies Act, 2013 caps total managerial remuneration at 11% of net profit.
    "Is management salary (total managerial remuneration) less than 11% of net profit?",
]

# Annual reports can be hundreds of pages and blow past the model's context
# window. When this list is non-empty, only PDF pages whose extracted text
# contains at least one of these keywords (case-insensitive) are uploaded —
# the rest of the report is dropped before it ever reaches the model. Leave
# empty to send the full PDF (subject to the automatic context-length fallback
# in analyser.ask_question).
ANALYSER_PDF_KEYWORDS: list[str] = [
    "salary", "remuneration", "managerial personnel", "kmp", "compensation",
]
