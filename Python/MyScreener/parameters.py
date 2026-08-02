"""
parameters.py – Quality/valuation screening parameters for a single stock.

Computes a fixed list of parameters (sales growth, profit growth, interest
coverage, NPM consistency, CFO/NP consistency, debt, valuation, PEG, EV/EBITDA,
dividend payout, capex intensity, pledged %…) from data already stored in
SQLite (ratios, financial_tables, growth-tables) and assigns each one a
red / orange / green (or "info" for non pass/fail metrics) status.

Public entry point: compute_parameters(company_id) -> list[dict]
Each dict: {
    "name": str, "value": str, "status": "green"|"orange"|"red"|"info",
    "detail": str, "raw": float | None   # numeric value, for filtering/sorting
}
"""

from __future__ import annotations

from typing import Any

import storage

GREEN, ORANGE, RED, INFO = "green", "orange", "red", "info"

# Stable ordered list of parameter names this module produces — used by the
# screener/filter UI to know which fields are available without having to
# compute them first.
PARAMETER_NAMES = [
    "Sales Growth 7Yrs",
    "Sales Growth 5Yrs",
    "Sales Growth 3Yrs",
    "Profit Growth 7Yrs",
    "Profit Growth 5Yrs",
    "Profit Growth 3Yrs",
    "ICR (EBIT/Interest)",
    "NPM Consistency (7Yr, >=8%)",
    "CFO/NP Consistency (7Yr, >=0.7)",
    "Debt/NP",
    "Stock P/E < 5Yr Avg PE",
    "PEG",
    "EV <= Market Cap",
    "EV/EBITDA",
    "Dividend Payout/CFO Consistency (7Yr, <40%)",
    "Capex/CFO",
    "Pledged %",
]


# ── Generic helpers ───────────────────────────────────────────────────────────

def _num(v: Any) -> float | None:
    """Coerce a ratio/table value (int, float, or '12%'/'-1,234' string) to float."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "").replace("%", "")
    if s in ("", "-", "—", "N/A"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _row_values(table: dict, label: str) -> tuple[list[str], list[Any]]:
    """Return (headers, values) for the row matching *label* (ignoring the '+' suffix)."""
    headers = table.get("headers", [])
    for row in table.get("rows", []):
        if row.get("label", "").replace(" +", "").strip() == label:
            return headers, row.get("values", [])
    return headers, []


def _child_row_values(table: dict, parent_label: str, child_label: str) -> tuple[list[str], list[Any]]:
    """Return (headers, values) for a child/expanded row under *parent_label*."""
    headers = table.get("headers", [])
    for row in table.get("rows", []):
        if row.get("label", "").replace(" +", "").strip() != parent_label:
            continue
        for child in row.get("children", []):
            if child.get("label", "").strip() == child_label:
                return headers, child.get("values", [])
    return headers, []


def _annual_series(headers: list[str], values: list[Any], n: int) -> list[float | None]:
    """Last *n* annual (non-TTM) numeric values, chronological order."""
    pairs = [(h, v) for h, v in zip(headers, values) if h.upper() != "TTM"]
    pairs = pairs[-n:]
    return [_num(v) for _, v in pairs]


def _growth_table_value(growth_tables: dict, table_name: str, period: str) -> float | None:
    return _num(growth_tables.get(table_name, {}).get(period))


def _score_status(passed: int, total: int) -> str:
    if total == 0:
        return RED
    ratio = passed / total
    if ratio >= 0.7:
        return GREEN
    if ratio >= 0.5:
        return ORANGE
    return RED


def _threshold_status(value: float | None, green_min: float | None = None,
                       orange_min: float | None = None, reverse: bool = False) -> str:
    """
    reverse=False: higher is better (value >= threshold passes).
    reverse=True:  lower is better (value <= threshold passes).
    """
    if value is None:
        return RED
    if reverse:
        if green_min is not None and value <= green_min:
            return GREEN
        if orange_min is not None and value <= orange_min:
            return ORANGE
        return RED
    else:
        if green_min is not None and value >= green_min:
            return GREEN
        if orange_min is not None and value >= orange_min:
            return ORANGE
        return RED


def _param(name: str, value: Any, status: str, detail: str = "", raw: float | None = None) -> dict:
    return {"name": name, "value": value, "status": status, "detail": detail, "raw": raw}


# ── Main entry point ──────────────────────────────────────────────────────────

def compute_parameters(company_id: int) -> list[dict]:
    ratios = storage.get_latest_ratios(company_id)
    pnl    = storage.get_latest_financial_table(company_id, "profit-loss")
    bs     = storage.get_latest_financial_table(company_id, "balance-sheet")
    cf     = storage.get_latest_financial_table(company_id, "cash-flow")
    growth = storage.get_latest_financial_table(company_id, "growth-tables")

    params: list[dict] = []

    # 1. Sales growth 7Years (ratios)
    v = _num(ratios.get("Sales growth 7Years"))
    params.append(_param("Sales Growth 7Yrs", v, _threshold_status(v, green_min=12), raw=v))

    # 2 & 3. Sales growth 5Years / 3Years (Compounded Sales Growth table)
    v5 = _growth_table_value(growth, "Compounded Sales Growth", "5 Years")
    params.append(_param("Sales Growth 5Yrs", v5, _threshold_status(v5, green_min=12), raw=v5))
    v3 = _growth_table_value(growth, "Compounded Sales Growth", "3 Years")
    params.append(_param("Sales Growth 3Yrs", v3, _threshold_status(v3, green_min=12), raw=v3))

    # 4. Profit growth 7years (ratios: Profit Var 7Yrs)
    v = _num(ratios.get("Profit Var 7Yrs"))
    params.append(_param("Profit Growth 7Yrs", v, _threshold_status(v, green_min=12), raw=v))

    # 5 & 6. Profit growth 5Years / 3Years (Compounded Profit Growth table)
    p5 = _growth_table_value(growth, "Compounded Profit Growth", "5 Years")
    params.append(_param("Profit Growth 5Yrs", p5, _threshold_status(p5, green_min=12), raw=p5))
    p3 = _growth_table_value(growth, "Compounded Profit Growth", "3 Years")
    params.append(_param("Profit Growth 3Yrs", p3, _threshold_status(p3, green_min=12), raw=p3))

    # 7. ICR = EBIT/Interest (ratios)
    icr = _num(ratios.get("ICR=EBIT/I≥5|3"))
    params.append(_param("ICR (EBIT/Interest)", icr,
                          _threshold_status(icr, green_min=5, orange_min=3), raw=icr))

    # 8. NPM: (Net Profit / Sales) * 100 for last 7 years, score >= 8 each
    pnl_headers = pnl.get("headers", [])
    _, sales_vals = _row_values(pnl, "Sales")
    _, np_vals    = _row_values(pnl, "Net Profit")
    sales_series = _annual_series(pnl_headers, sales_vals, 7)
    np_series    = _annual_series(pnl_headers, np_vals, 7)
    npm_pass = npm_total = 0
    for s, n in zip(sales_series, np_series):
        if s in (None, 0) or n is None:
            continue
        npm_total += 1
        if (n / s) * 100 >= 8:
            npm_pass += 1
    npm_pct = round(npm_pass / npm_total * 100, 1) if npm_total else None
    params.append(_param(
        "NPM Consistency (7Yr, >=8%)",
        f"{npm_pass}/{npm_total}" if npm_total else "N/A",
        _score_status(npm_pass, npm_total),
        raw=npm_pct,
    ))

    # 9. CFO/NP: score >= 0.7 each of last 7 years
    cf_headers = cf.get("headers", [])
    _, cfo_vals = _row_values(cf, "Cash from Operating Activity")
    cfo_series  = _annual_series(cf_headers, cfo_vals, 7)
    np_series7  = _annual_series(pnl_headers, np_vals, 7)
    cfo_pass = cfo_total = 0
    for cfo, n in zip(cfo_series, np_series7):
        if cfo is None or n in (None, 0):
            continue
        cfo_total += 1
        if (cfo / n) >= 0.7:
            cfo_pass += 1
    cfo_pct = round(cfo_pass / cfo_total * 100, 1) if cfo_total else None
    params.append(_param(
        "CFO/NP Consistency (7Yr, >=0.7)",
        f"{cfo_pass}/{cfo_total}" if cfo_total else "N/A",
        _score_status(cfo_pass, cfo_total),
        raw=cfo_pct,
    ))

    # 10. Debt/NP <= 2 (ratios)
    debt_np = _num(ratios.get("Debt/NP≤2|1"))
    params.append(_param("Debt/NP", debt_np,
                          _threshold_status(debt_np, green_min=2, reverse=True), raw=debt_np))

    # 11. Stock P/E < 5Yrs PE
    pe    = _num(ratios.get("Stock P/E"))
    pe5   = _num(ratios.get("5Yrs PE"))
    if pe is not None and pe5 is not None:
        pe_status = GREEN if pe < pe5 else RED
        pe_val = f"{pe} vs {pe5}"
        pe_raw = round(pe / pe5, 3) if pe5 else None
    else:
        pe_status, pe_val, pe_raw = RED, "N/A", None
    params.append(_param("Stock P/E < 5Yr Avg PE", pe_val, pe_status, raw=pe_raw))

    # 12. PEG = P/E / avg earnings growth (avg of last 5 YoY profit growth %)
    np6 = _annual_series(pnl_headers, np_vals, 6)  # need 6 points -> 5 yoy growths
    yoy_growths = []
    for prev, curr in zip(np6, np6[1:]):
        if prev in (None, 0) or curr is None:
            continue
        yoy_growths.append((curr - prev) / prev * 100)
    avg_earnings = sum(yoy_growths) / len(yoy_growths) if yoy_growths else None
    if pe is not None and avg_earnings not in (None, 0):
        peg = pe / avg_earnings
        peg_status = _threshold_status(peg, green_min=2, reverse=True)
        peg_val = round(peg, 2)
    else:
        peg, peg_status, peg_val = None, RED, "N/A"
    params.append(_param("PEG", peg_val, peg_status,
                          detail=f"avg earnings growth={round(avg_earnings, 2) if avg_earnings is not None else 'N/A'}%",
                          raw=peg))

    # 13. EV = Market Cap + Borrowings(latest) - Cash Equivalents(latest); EV <= Market Cap
    mcap = _num(ratios.get("Market Cap"))
    _, borrow_vals = _row_values(bs, "Borrowings")
    latest_borrowings = next((v for v in reversed([_num(x) for x in borrow_vals]) if v is not None), None)
    cash_equiv = _num(ratios.get("Cash Equivalents"))
    if mcap is not None and latest_borrowings is not None and cash_equiv is not None:
        ev = mcap + latest_borrowings - cash_equiv
        ev_status = GREEN if ev <= mcap else RED
        ev_val = round(ev, 2)
        ev_raw = round(ev / mcap, 3) if mcap else None
    else:
        ev, ev_status, ev_val, ev_raw = None, RED, "N/A", None
    params.append(_param("EV <= Market Cap", ev_val, ev_status,
                          detail=f"Market Cap={mcap}, Borrowings={latest_borrowings}, Cash Equiv={cash_equiv}",
                          raw=ev_raw))

    # 14. EV/EBITDA <= 10 (EBITDA = latest annual Operating Profit)
    _, op_vals = _row_values(pnl, "Operating Profit")
    latest_ebitda = next((v for v in reversed(_annual_series(pnl_headers, op_vals, len(op_vals))) if v is not None), None)
    if ev is not None and latest_ebitda not in (None, 0):
        ev_ebitda = ev / latest_ebitda
        ev_ebitda_status = _threshold_status(ev_ebitda, green_min=10, reverse=True)
        ev_ebitda_val = round(ev_ebitda, 2)
    else:
        ev_ebitda, ev_ebitda_val, ev_ebitda_status = None, "N/A", RED
    params.append(_param("EV/EBITDA", ev_ebitda_val, ev_ebitda_status, raw=ev_ebitda))

    # 15. Dividends paid / CFO <40%, scored over last 7 years
    _, div_vals = _child_row_values(cf, "Cash from Financing Activity", "Dividends paid")
    div_series  = _annual_series(cf_headers, div_vals, 7)
    cfo_series7 = _annual_series(cf_headers, cfo_vals, 7)
    div_pass = div_total = 0
    for div, cfo in zip(div_series, cfo_series7):
        if div is None or cfo in (None, 0):
            continue
        div_total += 1
        if (abs(div) / cfo) * 100 < 40:
            div_pass += 1
    div_pct = round(div_pass / div_total * 100, 1) if div_total else None
    params.append(_param(
        "Dividend Payout/CFO Consistency (7Yr, <40%)",
        f"{div_pass}/{div_total}" if div_total else "N/A",
        _score_status(div_pass, div_total),
        raw=div_pct,
    ))

    # 16. Fixed assets purchased / CFO — informational only, latest year
    _, capex_vals = _child_row_values(cf, "Cash from Investing Activity", "Fixed assets purchased")
    capex_latest = next((v for v in reversed(_annual_series(cf_headers, capex_vals, len(capex_vals))) if v is not None), None)
    cfo_latest   = next((v for v in reversed(_annual_series(cf_headers, cfo_vals, len(cfo_vals))) if v is not None), None)
    if capex_latest is not None and cfo_latest not in (None, 0):
        capex_ratio = round((abs(capex_latest) / cfo_latest) * 100, 1)
        capex_val = f"{capex_ratio}%"
    else:
        capex_ratio, capex_val = None, "N/A"
    params.append(_param("Capex/CFO", capex_val, INFO,
                          detail="Informational only — no pass/fail threshold", raw=capex_ratio))

    # 17. Pledged percentage < 30 (ratios)
    pledged = _num(ratios.get("Pledged percentage"))
    params.append(_param("Pledged %", pledged,
                          _threshold_status(pledged, green_min=30, reverse=True), raw=pledged))

    return params


def to_numeric(v: Any) -> float | None:
    """Public wrapper around the internal numeric coercion helper."""
    return _num(v)
