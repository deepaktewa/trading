"""
scraper.py – HTTP session with retries, rate limiting, and consolidated/standalone fallback.
"""

from __future__ import annotations

import time
import logging
from typing import Optional

import requests
from requests.exceptions import ConnectionError, HTTPError, Timeout

import config

log = logging.getLogger(__name__)


def build_session() -> requests.Session:
    """Return a requests.Session pre-loaded with the auth cookies from config."""
    session = requests.Session()
    session.cookies.update(config.COOKIES)
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Referer": config.BASE_URL,
            "X-Requested-With": "XMLHttpRequest",   # needed for some API calls
        }
    )
    return session


def get_with_retries(
    url: str,
    session: requests.Session,
    max_retries: int = config.MAX_RETRIES,
    delay: int = config.RETRY_DELAY,
    params: Optional[dict] = None,
    headers: Optional[dict] = None,
) -> Optional[requests.Response]:
    """
    GET *url* with automatic retry on connection / HTTP errors.
    Returns None only if all retries are exhausted (caller decides what to do).
    """
    attempt = 0
    while True:
        try:
            response = session.get(url, params=params, headers=headers, timeout=30)
            if response.status_code == 429:
                wait = int(response.headers.get("Retry-After", delay))
                log.warning("Rate-limited (429). Sleeping %ss …", wait)
                time.sleep(wait)
                continue
            response.raise_for_status()
            return response
        except (ConnectionError, Timeout) as exc:
            attempt += 1
            log.warning("[Retry %d/%d] Network error – %s", attempt, max_retries, exc)
        except HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else "?"
            if status == 404:
                log.debug("404 for %s – skipping.", url)
                return None           # caller handles missing pages gracefully
            attempt += 1
            log.warning("[Retry %d/%d] HTTP %s – %s", attempt, max_retries, status, exc)

        if attempt >= max_retries:
            log.error("Max retries (%d) reached for %s", max_retries, url)
            return None
        time.sleep(delay)


# ── Company page ──────────────────────────────────────────────────────────────

def fetch_company_page(
    symbol: str,
    session: requests.Session,
    mode: str = "auto",          # "auto" | "consolidated" | "standalone"
):
    """
    Fetch a company's screener page.

    mode="auto"         – try consolidated first; fall back to standalone if 404
                          (also detects when screener silently serves standalone
                          on the /consolidated/ URL by checking the page content)
    mode="consolidated" – only try consolidated; return None if not available
    mode="standalone"   – only try standalone

    Returns (response, is_consolidated) or (None, False) on total failure.
    """
    consolidated_url = config.COMPANY_URL.format(base=config.BASE_URL, symbol=symbol)
    standalone_url   = config.COMPANY_STANDALONE_URL.format(base=config.BASE_URL, symbol=symbol)

    if mode == "standalone":
        resp = get_with_retries(standalone_url, session)
        return resp, False

    if mode == "consolidated":
        resp = get_with_retries(consolidated_url, session)
        if resp is None:
            return None, False
        # Screener sometimes silently serves standalone even on /consolidated/
        # Detect by checking the URL it actually landed on or a page marker
        is_consol = _is_consolidated_page(resp)
        return resp, is_consol

    # mode == "auto" (default)
    resp = get_with_retries(consolidated_url, session)
    if resp is not None:
        if _is_consolidated_page(resp):
            return resp, True
        # Screener served standalone silently on the /consolidated/ URL
        log.info("%s: /consolidated/ returned standalone data – using it as standalone.", symbol)
        return resp, False

    # Explicit fallback to standalone
    log.info("%s: consolidated not available, falling back to standalone.", symbol)
    resp = get_with_retries(standalone_url, session)
    return resp, False


def _is_consolidated_page(resp) -> bool:
    """
    Screener includes data-consolidated="true" on the #company-info div
    when the page is actually consolidated.
    """
    return b'data-consolidated="true"' in resp.content


# ── Quick / custom ratios (JS-loaded, needs warehouse_id) ─────────────────────

def fetch_quick_ratios(
    warehouse_id: int | str,
    session: requests.Session,
) -> Optional[requests.Response]:
    """
    Fetch the HTML fragment containing the user's custom quick-ratio <li> elements.
    These are NOT present in the initial page HTML — screener loads them via JS
    using the warehouse_id (different from company_id).
    Returns the raw Response so the caller can parse the HTML fragment.
    """
    url = config.QUICK_RATIOS_API.format(
        base=config.BASE_URL,
        warehouse_id=warehouse_id,
    )
    time.sleep(config.SCHEDULE_DELAY)
    return get_with_retries(url, session)


# ── Expandable rows ───────────────────────────────────────────────────────────

def fetch_schedule(
    company_id: int | str,
    parent: str,
    section: str,
    session: requests.Session,
    page_url: Optional[str] = None,
    is_consolidated: bool = False,
) -> Optional[dict]:
    """
    Fetch the JSON payload for a '+' expandable row in financial tables.
    Maps to Company.showSchedule(parent, section, …) in screener's own JS
    (see company.customisation.js): when the page is consolidated, the JS
    appends an empty `consolidated` query param to the request context.
    Without it, the API silently computes the schedule against standalone
    figures even though the visible table on the page is consolidated.
    Returns parsed JSON dict/list, or None on failure.
    """
    url = config.SCHEDULE_API.format(
        base=config.BASE_URL,
        company_id=company_id,
        parent=parent,
        section=section,
    )
    if is_consolidated:
        url += "&consolidated="
    headers = {"Referer": page_url} if page_url else None
    time.sleep(config.SCHEDULE_DELAY)
    resp = get_with_retries(url, session, headers=headers)
    if resp is None:
        return None
    try:
        return resp.json()
    except Exception as exc:
        log.warning("JSON decode error for schedule %s/%s: %s", parent, section, exc)
        return None


def fetch_commentary(
    company_id: int | str,
    session: requests.Session,
    page_url: Optional[str] = None,
) -> Optional[str]:
    """
    Fetch the "Read More" modal HTML (About + Key Points wiki commentary).
    Requires a currently logged-in session — screener.in redirects
    anonymous/expired sessions to /register/?next=..., which we detect and
    treat as a failure (returns None) rather than the redirected HTML.
    """
    url = config.COMMENTARY_API.format(base=config.BASE_URL, company_id=company_id)
    headers = {"Referer": page_url} if page_url else None
    time.sleep(config.SCHEDULE_DELAY)
    resp = get_with_retries(url, session, headers=headers)
    if resp is None:
        return None
    if "/register/" in resp.url:
        log.warning("Commentary fetch for company %s redirected to /register/ — session not logged in.", company_id)
        return None
    return resp.text


def fetch_shareholders(
    company_id: int | str,
    classification: str,
    period: str,           # "quarterly" | "yearly"
    session: requests.Session,
    page_url: Optional[str] = None,
) -> Optional[dict]:
    """
    Fetch the JSON payload for a '+' expandable shareholder row.
    Maps to Company.showShareholders(classification, period, …) in screener JS.
    """
    url = config.SHAREHOLDERS_API.format(
        base=config.BASE_URL,
        company_id=company_id,
        classification=classification,
        period=period,
    )
    headers = {"Referer": page_url} if page_url else None
    time.sleep(config.SCHEDULE_DELAY)
    resp = get_with_retries(url, session, headers=headers)
    if resp is None:
        return None
    try:
        return resp.json()
    except Exception as exc:
        log.warning("JSON decode for shareholders %s/%s: %s", classification, period, exc)
        return None


# ── Stock listing ─────────────────────────────────────────────────────────────

def fetch_listing_page(page: int, session: requests.Session) -> Optional[requests.Response]:
    """Fetch one page of the screener stock listing."""
    url = config.STOCK_LIST_URL.format(base=config.BASE_URL, page=page)
    return get_with_retries(url, session)
