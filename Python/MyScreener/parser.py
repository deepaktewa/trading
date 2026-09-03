"""
parser.py – Extract every section from a screener.in company page.

All public functions accept a BeautifulSoup object and return plain dicts/lists
so they can be stored directly as JSON in SQLite.

Sections covered
────────────────
1.  parse_meta          – company id, name, symbol, sector, industry
2.  parse_ratios        – all key ratios (top + custom quick-ratios)
3.  parse_table         – generic financial table parser (quarterly, P&L, balance sheet,
                          cash flow, ratios-table).  Called per section id.
4.  parse_shareholding  – shareholding pattern (quarterly + yearly)

Expandable rows ('+' buttons) are fetched separately by main.py via the
screener API (scraper.fetch_schedule / scraper.fetch_shareholders) and then
merged using merge_schedule_rows() / merge_shareholder_rows().
"""

from __future__ import annotations

import re
import logging
from typing import Any

from bs4 import BeautifulSoup, Tag

log = logging.getLogger(__name__)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _clean(text: str) -> str:
    """Strip whitespace, remove non-breaking spaces."""
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _clean_preserve_newlines(text: str) -> str:
    """Like _clean() but keeps line breaks (collapses only spaces/tabs within a line)."""
    text = text.replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def _to_number(text: str):
    """Try to convert a cell value to int/float; return original string if not possible."""
    t = _clean(text).replace(",", "").replace("%", "").strip()
    if t in ("", "-", "—", "N/A"):
        return None
    try:
        return int(t)
    except ValueError:
        pass
    try:
        return float(t)
    except ValueError:
        return t  # keep as string (e.g. dates)


def _parse_generic_table(section: Tag) -> dict:
    """
    Parse any screener financial table inside *section* into:
    {
        "headers": ["Mar 2020", "Mar 2021", …],
        "rows": [
            {"label": "Sales", "values": [3115, 3800, …], "expandable": True},
            …
        ]
    }
    """
    table = section.find("table")
    if not table:
        return {"headers": [], "rows": []}

    # Headers
    header_cells = table.find("thead").find("tr").find_all("th")
    headers = [_clean(th.get_text()) for th in header_cells[1:]]  # skip first (label col)

    # Rows
    rows = []
    for tr in table.find("tbody").find_all("tr"):
        tds = tr.find_all("td")
        if not tds:
            continue

        label_td = tds[0]
        # Detect expandable row (+)
        btn = label_td.find("button")
        expandable = False
        onclick_meta = {}
        if btn:
            expandable = True
            onclick = btn.get("onclick", "")
            # Company.showSchedule('Sales', 'profit-loss', this)
            m = re.search(r"showSchedule\('([^']+)',\s*'([^']+)'", onclick)
            if m:
                onclick_meta = {"parent": m.group(1), "section": m.group(2)}
            # Company.showShareholders('promoters', 'quarterly', this)
            m2 = re.search(r"showShareholders\('([^']+)',\s*'([^']+)'", onclick)
            if m2:
                onclick_meta = {"classification": m2.group(1), "period": m2.group(2)}

        label = _clean(label_td.get_text())
        values = [_to_number(td.get_text()) for td in tds[1:]]

        rows.append(
            {
                "label":      label,
                "values":     values,
                "expandable": expandable,
                "meta":       onclick_meta,
                "children":   [],
            }
        )

    return {"headers": headers, "rows": rows}


# ── 1. Meta ───────────────────────────────────────────────────────────────────

def parse_meta(soup: BeautifulSoup) -> dict:
    """
    Returns company_id, name, symbol, sector, industry, is_consolidated.
    company_id is extracted from data-company-id attribute.
    """
    info_div = soup.find("div", id="company-info")
    company_id = int(info_div["data-company-id"]) if info_div else None
    warehouse_id = int(info_div["data-warehouse-id"]) if info_div else None
    is_consolidated = (info_div.get("data-consolidated", "false").lower() == "true") if info_div else False

    # Name from <h1>
    h1 = soup.find("h1")
    name = _clean(h1.get_text()) if h1 else ""

    # Symbol from canonical URL / breadcrumb
    symbol = ""
    canonical = soup.find("link", rel="canonical")
    if canonical:
        m = re.search(r"/company/([^/]+)/", canonical.get("href", ""))
        if m:
            symbol = m.group(1)
    # Fallback: NSE link
    if not symbol:
        nse_link = soup.find("a", href=re.compile(r"nseindia.com/get-quotes/equity\?symbol="))
        if nse_link:
            symbol = nse_link["href"].split("symbol=")[-1]

    # Sector / Industry from peers section
    sector = industry = ""
    peers_section = soup.find("section", id="peers")
    if peers_section:
        sub_p = peers_section.find("p", class_="sub")
        if sub_p:
            for a in sub_p.find_all("a"):
                title = (a.get("title") or "").strip()
                text = a.get_text(strip=True)
                if title == "Sector":
                    sector = text
                elif title == "Industry":
                    industry = text

    return {
        "company_id": company_id,
        "warehouse_id": warehouse_id,
        "symbol": symbol,
        "name": name,
        "sector": sector,
        "industry": industry,
        "is_consolidated": is_consolidated,
    }


def parse_about(soup: BeautifulSoup) -> str:
    """
    Returns the short company "About" description shown on the main company
    page (the teaser text before "Read More" — full text, not truncated,
    it's just CSS-clamped on the page). For the full "About" + "Key Points"
    wiki commentary (the "Read More" modal content), see parse_commentary().
    """
    div = soup.find("div", class_="about")
    if not div:
        return ""
    for sup in div.find_all("sup"):
        sup.decompose()
    return _clean(div.get_text())


def parse_commentary(html_fragment: str) -> dict:
    """
    Parse the HTML fragment returned by /wiki/company/{id}/commentary/v2/
    (the "Read More" modal). The raw AJAX response is just the inner content —
    a <div class="modal-content"> wrapper only appears once screener.in embeds
    it in the full <dialog>, so we search the fragment directly rather than
    requiring that wrapper.
    Returns {"about": str, "key_points": str}.
    The content has one <div class="strong upper ..."> heading per section
    ("About", "Key Points", ...) each immediately followed by a
    <div class="sub"> holding the section's paragraphs.
    Footnote/citation markers (superscript "[n]" links) are stripped;
    paragraphs are joined with blank lines, preserving <br> line breaks.
    """
    result = {"about": "", "key_points": ""}
    if not html_fragment:
        return result

    soup = BeautifulSoup(html_fragment, "lxml")
    root = soup.find("div", class_="modal-content") or soup

    headings = root.find_all("div", class_="strong")
    for heading in headings:
        title = _clean(heading.get_text()).split("[")[0].strip().lower()
        sub = heading.find_next_sibling("div", class_="sub")
        if not sub:
            continue
        for sup in sub.find_all("sup"):
            sup.decompose()
        for br in sub.find_all("br"):
            br.replace_with("\n")
        paragraphs = [_clean_preserve_newlines(p.get_text()) for p in sub.find_all("p")]
        text = "\n\n".join(pa for pa in paragraphs if pa) or _clean_preserve_newlines(sub.get_text())

        if title == "about":
            result["about"] = text
        elif title == "key points":
            result["key_points"] = text

    return result


# ── 2. Key Ratios ─────────────────────────────────────────────────────────────

def parse_ratios(soup: BeautifulSoup) -> dict:
    """
    Returns {"Market Cap": "1,93,885 Cr.", "Current Price": "7304", …}
    covering ONLY the default ratios present in the initial page HTML
    (data-source="default").  Custom quick-ratios are loaded via JS and
    must be fetched separately – see parse_quick_ratios().

    For 'High / Low' the value is stored as [high, low].
    """
    ratios: dict[str, Any] = {}
    ratios_div = soup.find("div", class_="company-ratios")
    if not ratios_div:
        return ratios

    for li in ratios_div.find_all("li"):
        name_tag = li.find("span", class_="name")
        number_tags = li.find_all("span", class_="number")
        if not name_tag or not number_tags:
            continue
        key = _clean(name_tag.get_text())
        values = [_clean(n.get_text()) for n in number_tags]
        if len(values) == 1:
            ratios[key] = _to_number(values[0])
        else:
            # e.g. "High / Low" → two number spans
            ratios[key] = [_to_number(v) for v in values]

    return ratios


def parse_quick_ratios(html_fragment: str) -> dict:
    """
    Parse the HTML fragment returned by /api/company/{warehouse_id}/quick_ratios/
    and return a dict of {name: value} for all custom/quick ratios.
    These are the ratios that are loaded via JavaScript after page load and are
    NOT present in the initial page source.
    """
    ratios: dict[str, Any] = {}
    if not html_fragment:
        return ratios
    soup = BeautifulSoup(html_fragment, "lxml")
    for li in soup.find_all("li"):
        name_tag = li.find("span", class_="name")
        number_tags = li.find_all("span", class_="number")
        if not name_tag:
            continue
        key = _clean(name_tag.get_text())
        if not key:
            continue
        values = [_clean(n.get_text()) for n in number_tags]
        if len(values) == 0:
            ratios[key] = None
        elif len(values) == 1:
            ratios[key] = _to_number(values[0])
        else:
            ratios[key] = [_to_number(v) for v in values]
    return ratios


# ── 3. Financial Tables ───────────────────────────────────────────────────────

SECTION_IDS = {
    "quarters":       "Quarterly Results",
    "profit-loss":    "Profit & Loss",
    "balance-sheet":  "Balance Sheet",
    "cash-flow":      "Cash Flow",
    "ratios":         "Ratios",
}


def parse_financial_section(soup: BeautifulSoup, section_id: str) -> dict:
    """
    Parse one of the standard financial table sections.
    section_id: 'quarters' | 'profit-loss' | 'balance-sheet' | 'cash-flow' | 'ratios'
    """
    section = soup.find("section", id=section_id)
    if not section:
        log.debug("Section '%s' not found in page.", section_id)
        return {"headers": [], "rows": []}
    return _parse_generic_table(section)


def parse_growth_tables(soup: BeautifulSoup) -> dict:
    """
    Parse the small "ranges-table" widgets at the bottom of the Profit & Loss
    section: Compounded Sales Growth, Compounded Profit Growth,
    Stock Price CAGR, Return on Equity.

    Returns:
        {
          "Compounded Sales Growth": {"10 Years": "9%", "5 Years": "10%", ...},
          "Compounded Profit Growth": {...},
          "Stock Price CAGR": {...},
          "Return on Equity": {...},
        }
    """
    section = soup.find("section", id="profit-loss")
    if not section:
        log.debug("Section 'profit-loss' not found in page.")
        return {}

    result = {}
    for table in section.find_all("table", class_="ranges-table"):
        th = table.find("th")
        if not th:
            continue
        title = _clean(th.get_text())
        rows = table.find_all("tr")[1:]   # skip title row
        values = {}
        for tr in rows:
            tds = tr.find_all("td")
            if len(tds) != 2:
                continue
            label = _clean(tds[0].get_text()).rstrip(":")
            values[label] = _clean(tds[1].get_text())
        result[title] = values

    return result


# ── 4. Shareholding ───────────────────────────────────────────────────────────

def _parse_shp_table(table: Tag) -> dict:
    """Parse a shareholding table (quarterly or yearly tab)."""
    if not table:
        return {"headers": [], "rows": []}

    header_row = table.find("thead").find("tr")
    headers = [_clean(th.get_text()) for th in header_row.find_all("th")[1:]]

    rows = []
    for tr in table.find("tbody").find_all("tr"):
        tds = tr.find_all("td")
        if not tds:
            continue

        label_td = tds[0]
        btn = label_td.find("button")
        expandable = False
        onclick_meta = {}
        if btn:
            expandable = True
            onclick = btn.get("onclick", "")
            m = re.search(r"showShareholders\('([^']+)',\s*'([^']+)'", onclick)
            if m:
                onclick_meta = {"classification": m.group(1), "period": m.group(2)}

        label = _clean(label_td.get_text())
        values = [_clean(td.get_text()) for td in tds[1:]]

        rows.append(
            {
                "label":      label,
                "values":     values,
                "expandable": expandable,
                "meta":       onclick_meta,
                "children":   [],
            }
        )

    return {"headers": headers, "rows": rows}


def parse_shareholding(soup: BeautifulSoup) -> dict:
    """
    Returns {"quarterly": {headers, rows}, "yearly": {headers, rows}}
    """
    section = soup.find("section", id="shareholding")
    if not section:
        return {"quarterly": {"headers": [], "rows": []}, "yearly": {"headers": [], "rows": []}}

    q_div = section.find("div", id="quarterly-shp")
    y_div = section.find("div", id="yearly-shp")

    return {
        "quarterly": _parse_shp_table(q_div.find("table") if q_div else None),
        "yearly": _parse_shp_table(y_div.find("table") if y_div else None),
    }


# ── 5. Merge expandable rows returned by the screener API ────────────────────

def merge_schedule_rows(table_data: dict, parent_label: str, schedule_payload) -> dict:
    """
    Merge the JSON response from /api/company/{id}/schedules/ into the
    appropriate parent row's 'children' key.

    Actual screener API format:
        {
          "Child Row Label": {"Mar 2023": "123", "Mar 2024": "456", ...},
          ...
        }

    We BOTH:
      1. Align values to the parent table's column headers (best-effort; some
         may be "" when the API returns different periods than the HTML table).
      2. Store the complete raw period_map so the UI can always display ALL
         available data regardless of header mismatch.
    """
    if not schedule_payload or not isinstance(schedule_payload, dict):
        return table_data

    headers = table_data.get("headers", [])

    children = []
    for child_label, period_map in schedule_payload.items():
        if not isinstance(period_map, dict):
            continue
        # Try to align to table headers
        values = [_clean(str(period_map.get(h, ""))) for h in headers]
        children.append({
            "label":      child_label,
            "values":     values,
            "period_map": dict(period_map),   # ← full raw data, never empty
            "expandable": False,
            "meta":       {},
            "children":   [],
        })

    for row in table_data.get("rows", []):
        if row["expandable"] and row["meta"].get("parent", "").lower().strip() == parent_label.lower().strip():
            row["children"] = children
            break

    return table_data


def merge_shareholder_rows(shp_data: dict, classification: str, period: str, payload) -> dict:
    """
    Merge shareholder detail rows into the parent row's 'children' key.
    """
    if not payload:
        return shp_data

    children = payload if isinstance(payload, list) else payload.get("data", [])
    tab = shp_data.get(period, {})

    for row in tab.get("rows", []):
        meta = row.get("meta", {})
        if meta.get("classification") == classification and row["expandable"]:
            row["children"] = children
            break

    return shp_data


# ── 5b. Documents (Annual Reports, Credit Ratings, Concalls…) ────────────────

def parse_annual_report_link(soup: BeautifulSoup) -> dict | None:
    """
    Return the most recent Annual Report entry from the Documents section:
    {"label": "Financial Year 2026", "url": "https://www.bseindia.com/..."}
    or None if not found.
    """
    section = soup.find("section", id="documents")
    if not section:
        return None

    for h3 in section.find_all("h3"):
        if _clean(h3.get_text()).lower() != "annual reports":
            continue
        container = h3.find_parent("div", class_="documents")
        if not container:
            continue
        first_link = container.find("a")
        if not first_link or not first_link.get("href"):
            continue
        # Link text is like "Financial Year 2026from bse" — strip the trailing source tag.
        raw_text = _clean(first_link.get_text())
        label = re.sub(r"from\s+\w+\s*$", "", raw_text).strip()
        return {"label": label, "url": first_link["href"]}

    return None


# ── 6. Stock listing page ─────────────────────────────────────────────────────

def parse_stock_listing(soup: BeautifulSoup) -> list[dict]:
    """
    Parse a screener listing page and return list of:
      {"symbol": "DIVISLAB", "name": "Divis Laboratories Ltd", "href": "/company/DIVISLAB/consolidated/"}
    """
    table = soup.find("table")
    if not table:
        return []

    results = []
    for tr in table.find_all("tr")[1:]:   # skip header
        tds = tr.find_all("td")
        if len(tds) < 2:
            continue
        link = tds[1].find("a")
        if not link:
            continue
        href = link.get("href", "")
        m = re.search(r"/company/([^/]+)/", href)
        symbol = m.group(1) if m else ""
        name = _clean(link.get_text())
        if symbol and "Median" not in name:
            results.append({"symbol": symbol, "name": name, "href": href})

    return results
