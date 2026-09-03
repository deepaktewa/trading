"""
app.py – MyScreener Streamlit UI

Run:
  cd MyScreener && conda run -n myscreener streamlit run app.py --server.port 8502
"""

from __future__ import annotations

import sys
import json
import re
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

sys.path.insert(0, str(Path(__file__).parent))

import config
import storage
import scraper
import parser as p
import parameters as prm
import screener_filters as sf
import analyser
from bs4 import BeautifulSoup

# ─────────────────────────────────────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="MyScreener",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

SECTIONS = [
    ("quarters",      "📅 Quarterly Results"),
    ("profit-loss",   "💰 Profit & Loss"),
    ("balance-sheet", "🏦 Balance Sheet"),
    ("cash-flow",     "💸 Cash Flows"),
    ("ratios",        "📐 Ratios"),
]

# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  div[data-testid="metric-container"] {
    background: #f0f4ff; border-radius: 8px; padding: 8px 12px;
  }
  .stDataFrame { font-size: 0.85rem; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def table_to_df(table_data: dict) -> pd.DataFrame:
    """
    Convert {headers, rows} → DataFrame.
    Parent rows with children are shown with a ▾ prefix,
    followed by indented child rows.
    For children, values are pulled from period_map (raw API data) first,
    falling back to aligned values — this handles TTM / period mismatch correctly.
    """
    headers = table_data.get("headers", [])
    rows    = table_data.get("rows", [])
    if not rows:
        return pd.DataFrame()

    records = []
    for row in rows:
        label    = row.get("label", "").replace(" +", "").strip()
        children = row.get("children", [])
        prefix   = "▾ " if children else "  "
        rec = {"Particulars": prefix + label}
        for i, h in enumerate(headers):
            vals = row.get("values", [])
            rec[h] = vals[i] if i < len(vals) else ""
        records.append(rec)

        for child in children:
            c_rec = {"Particulars": "    └ " + child.get("label", "")}
            period_map = child.get("period_map")
            for i, h in enumerate(headers):
                if period_map:
                    # Use raw period_map — handles TTM/header mismatches
                    c_rec[h] = period_map.get(h, "")
                else:
                    vals = child.get("values", [])
                    c_rec[h] = vals[i] if i < len(vals) else ""
            records.append(c_rec)

    return pd.DataFrame(records).set_index("Particulars")


def to_numeric_series(values: list) -> list:
    result = []
    for v in values:
        if v is None or v == "":
            result.append(None)
            continue
        try:
            result.append(float(str(v).replace(",", "").replace("%", "").strip()))
        except (ValueError, AttributeError):
            result.append(None)
    return result


def render_financial_section(section_id: str, title: str, company_id: int):
    """Full render of one financial section: table + expanded sub-rows + chart."""
    table_data = storage.get_latest_financial_table(company_id, section_id)
    if not table_data or not table_data.get("rows"):
        st.info(f"No data saved for {title}.")
        return

    headers = table_data.get("headers", [])
    rows    = table_data.get("rows", [])

    st.caption(f"{len(headers)} periods · {len(rows)} rows")

    # ── Full table (parents + children inline) ────────────────────────────────
    df = table_to_df(table_data)
    st.dataframe(df, use_container_width=True, height=min(80 + len(df) * 33, 650))

    if section_id == "profit-loss":
        render_growth_tables(company_id)

    # ── Per-row expanders with FULL data from raw period_map ──────────────────
    exp_rows = [r for r in rows if r.get("children")]
    if exp_rows:
        st.markdown("##### 🔍 Expanded Detail  (all available periods)")
        for row in exp_rows:
            parent_label = row.get("label", "").replace(" +", "").strip()
            children     = row.get("children", [])
            with st.expander(f"▸  {parent_label}  —  {len(children)} sub-row(s)", expanded=False):
                for child in children:
                    child_label = child.get("label", "")
                    # Use raw period_map if available — it contains ALL periods
                    # including ones that may not be in the main table headers.
                    # Fall back to aligned values if period_map not stored.
                    period_map = child.get("period_map")

                    if period_map:
                        # Sort periods chronologically using the stored order
                        # (period_map preserves insertion order in Python 3.7+)
                        all_periods = list(period_map.keys())
                        all_values  = [period_map[p] for p in all_periods]

                        # Check if aligned values are all empty (mismatch case)
                        aligned_vals = child.get("values", [])
                        has_aligned  = any(v not in ("", None) for v in aligned_vals)

                        # Show warning badge if main table values are all empty
                        badge = "" if has_aligned else " ⚠️ periods differ from main table"
                        st.markdown(f"**{child_label}**{badge}")

                        # Full period table from raw data
                        c_df = pd.DataFrame(
                            {"Period": all_periods, "Value": all_values}
                        ).set_index("Period")
                        st.dataframe(c_df.T, use_container_width=True)

                        # Chart from raw data
                        vals_num = to_numeric_series(all_values)
                        if any(v is not None for v in vals_num):
                            fig_c = go.Figure(go.Scatter(
                                x=all_periods, y=vals_num,
                                mode="lines+markers",
                                name=child_label,
                                line=dict(width=2, color="steelblue"),
                            ))
                            fig_c.update_layout(
                                height=230,
                                margin=dict(t=10, b=40, l=10, r=10),
                                xaxis_tickangle=-45,
                                hovermode="x unified",
                            )
                            st.plotly_chart(fig_c, use_container_width=True)
                    else:
                        # Legacy: no period_map stored, use aligned values
                        st.markdown(f"**{child_label}**")
                        c_rec = {}
                        for i, h in enumerate(headers):
                            vals = child.get("values", [])
                            c_rec[h] = vals[i] if i < len(vals) else ""
                        c_df = pd.DataFrame([c_rec]).T
                        c_df.columns = ["Value"]
                        st.dataframe(c_df, use_container_width=True)

                    st.markdown("---")


    # ── Multi-row overlay trend chart ─────────────────────────────────────────
    st.markdown("##### 📈 Trend Chart")
    chartable_labels = [
        r.get("label", "").replace(" +", "").strip()
        for r in rows
        if any(isinstance(v, (int, float)) for v in r.get("values", []))
    ]
    if not chartable_labels:
        st.caption("No numeric rows to chart.")
        return

    selected_labels = st.multiselect(
        "Select rows to overlay",
        chartable_labels,
        default=chartable_labels[:min(3, len(chartable_labels))],
        key=f"chart_{section_id}",
    )
    if selected_labels:
        fig = go.Figure()
        for label in selected_labels:
            row_obj = next(
                (r for r in rows if r.get("label","").replace(" +","").strip() == label), None
            )
            if row_obj:
                vals_num = to_numeric_series(row_obj.get("values", []))
                fig.add_trace(go.Scatter(
                    x=headers, y=vals_num,
                    mode="lines+markers", name=label, line=dict(width=2),
                ))
        fig.update_layout(
            height=380,
            margin=dict(t=10, b=50),
            xaxis_tickangle=-45,
            legend=dict(orientation="h", y=-0.35),
            hovermode="x unified",
        )
        st.plotly_chart(fig, use_container_width=True)


def render_growth_tables(company_id: int):
    """Render the Compounded Sales/Profit Growth, Stock Price CAGR & RoE mini-tables."""
    growth_data = storage.get_latest_financial_table(company_id, "growth-tables")
    if not growth_data:
        return

    st.markdown("##### 📐 Growth & Returns")
    titles = list(growth_data.keys())
    cols = st.columns(len(titles)) if titles else []
    for col, title in zip(cols, titles):
        with col:
            st.markdown(f"**{title}**")
            values = growth_data[title]
            df = pd.DataFrame(list(values.items()), columns=["Period", "Value"])
            st.dataframe(df, use_container_width=True, hide_index=True)


_STATUS_COLOR = {"green": "#1e7e34", "orange": "#e0900d", "red": "#c0392b", "info": "#5b6b7c"}


def render_parameters(company_id: int):
    """Render the quality/valuation screening parameters as a colored row of tiles."""
    params = prm.compute_parameters(company_id)
    if not params:
        st.info("No parameters could be computed (missing data).")
        return

    st.markdown("##### 🚦 Screening Parameters")
    cols = st.columns(4)
    for i, param in enumerate(params):
        color = _STATUS_COLOR.get(param["status"], "#888")
        with cols[i % 4]:
            st.markdown(
                f"""
                <div style="border:1px solid {color}; border-radius:8px; padding:8px 10px; margin-bottom:10px;">
                  <div style="font-size:0.78rem; color:gray;">{param['name']}</div>
                  <div style="font-size:1.1rem; font-weight:bold; color:{color};">{param['value']}</div>
                  {f'<div style="font-size:0.7rem; color:gray;">{param["detail"]}</div>' if param.get('detail') else ''}
                </div>
                """,
                unsafe_allow_html=True,
            )


def register_documents(symbol: str) -> tuple[bool, str]:
    """Lightweight fetch — just (re)registers the Documents section links, no full rescrape."""
    stock = next((s for s in storage.get_all_stocks() if s["symbol"] == symbol), None)
    if not stock:
        return False, f"{symbol} not scraped yet."
    company_id = stock["company_id"]

    session = scraper.build_session()
    resp, _ = scraper.fetch_company_page(symbol, session, mode="auto")
    if resp is None:
        return False, "Could not fetch page. Check cookies in ⚙️ Settings."

    soup = BeautifulSoup(resp.content, "lxml")

    about = p.parse_about(soup)
    if about:
        storage.save_about(company_id, about)

    annual_report = p.parse_annual_report_link(soup)
    if annual_report:
        storage.save_document(company_id, "annual_report", annual_report["label"], annual_report["url"])

    commentary_html = scraper.fetch_commentary(company_id, session, page_url=resp.url)
    key_points = ""
    if commentary_html:
        commentary = p.parse_commentary(commentary_html)
        if commentary.get("about"):
            about = commentary["about"]
            storage.save_about(company_id, about)
        key_points = commentary.get("key_points", "")
        if key_points:
            storage.save_key_points(company_id, key_points)

    if not annual_report and not about:
        return False, "No annual report link or About text found on the page."

    parts = []
    if annual_report:
        parts.append(f"annual report ({annual_report['label']})")
    if about:
        parts.append("about text")
    if key_points:
        parts.append("key points")
    else:
        parts.append("key points unavailable — session may not be logged in (check cookies)")
    return True, f"Registered: {', '.join(parts)}"


def delete_stock_data(symbol: str) -> str:
    conn   = storage.get_connection()
    symbol = symbol.upper()
    stock  = conn.execute("SELECT * FROM stocks WHERE symbol=?", (symbol,)).fetchone()
    if not stock:
        conn.execute("DELETE FROM scrape_log WHERE symbol=?", (symbol,))
        conn.commit()
        return f"⚠️ {symbol} was only in scrape_log – removed."
    cid = stock["company_id"]
    for tbl, col in [
        ("ratios", "company_id"), ("financial_tables", "company_id"),
        ("shareholding", "company_id"), ("documents", "company_id"),
        ("analyser_answers", "company_id"), ("stocks", "company_id"),
    ]:
        conn.execute(f"DELETE FROM {tbl} WHERE {col}=?", (cid,))
    conn.execute("DELETE FROM scrape_log WHERE symbol=?", (symbol,))
    conn.commit()
    return f"✅ {symbol} deleted from all tables."


def scrape_and_save(symbol: str, log_area, mode: str = "auto", debug: bool = False) -> bool:
    logs: list[str] = []

    def emit(msg: str):
        logs.append(msg)
        log_area.code("\n".join(logs), language="")

    debug_dir = None
    if debug:
        debug_dir = Path(__file__).parent / "debug_scrapes" / symbol
        debug_dir.mkdir(parents=True, exist_ok=True)

    mode_label = {"auto": "consolidated → standalone fallback",
                  "consolidated": "consolidated only",
                  "standalone": "standalone only"}.get(mode, mode)
    emit(f"🔄  Starting scrape for {symbol}  [{mode_label}] …")
    session = scraper.build_session()

    emit("📡  Fetching company page …")
    resp, is_consolidated = scraper.fetch_company_page(symbol, session, mode=mode)
    if resp is None:
        emit("❌  Could not fetch page. Check cookies in ⚙️ Settings.")
        return False

    emit(f"✔   Got page ({len(resp.content):,} bytes · consolidated={is_consolidated})")

    if debug_dir:
        page_file = debug_dir / "page.html"
        page_file.write_bytes(resp.content)
        emit(f"🐛  Saved raw HTML → {page_file}")

    soup = BeautifulSoup(resp.content, "lxml")

    meta         = p.parse_meta(soup)
    meta["is_consolidated"] = is_consolidated
    company_id   = meta.get("company_id")
    warehouse_id = meta.get("warehouse_id")

    if not company_id:
        emit("❌  company_id not found – aborting.")
        return False

    emit(f"🏢  {meta.get('name')}  |  ID={company_id}  |  {meta.get('sector')}")
    delete_stock_data(symbol)
    emit("🗑️   Old data cleared (replace mode)")

    storage.upsert_stock(meta)
    storage.log_start(symbol)
    emit("💾  Meta saved")

    # Ratios
    ratios = p.parse_ratios(soup)
    if warehouse_id:
        emit("📡  Fetching quick ratios …")
        qr = scraper.fetch_quick_ratios(warehouse_id, session)
        if qr and qr.status_code == 200:
            ratios.update(p.parse_quick_ratios(qr.text))
    storage.save_ratios(company_id, ratios)
    emit(f"💾  Ratios saved ({len(ratios)} items)")

    # Financial tables
    for section_id, title in SECTIONS:
        title_plain = title.split(" ", 1)[1] if " " in title else title
        emit(f"📡  '{title_plain}' …")
        table_data = p.parse_financial_section(soup, section_id)
        for row in [r for r in table_data["rows"] if r["expandable"]]:
            parent  = row["meta"].get("parent", "")
            schedule_section = row["meta"].get("section", section_id)
            payload = scraper.fetch_schedule(
                company_id, parent, schedule_section, session,
                page_url=resp.url, is_consolidated=is_consolidated,
            )
            if debug_dir:
                safe_parent = re.sub(r"[^A-Za-z0-9_-]+", "_", parent)
                sched_file = debug_dir / f"schedule_{section_id}_{safe_parent}.json"
                sched_file.write_text(json.dumps(payload, indent=2))
            if payload:
                p.merge_schedule_rows(table_data, parent, payload)
        storage.save_financial_table(company_id, section_id, table_data)
        kids = sum(len(r.get("children", [])) for r in table_data["rows"])
        emit(f"     💾  {len(table_data['rows'])} rows · {kids} expanded sub-rows")

    # Growth tables (Compounded Sales/Profit Growth, Stock Price CAGR, RoE)
    emit("📡  Growth tables …")
    growth_data = p.parse_growth_tables(soup)
    storage.save_financial_table(company_id, "growth-tables", growth_data)
    if debug_dir:
        (debug_dir / "growth_tables.json").write_text(json.dumps(growth_data, indent=2))
    emit(f"     💾  {len(growth_data)} growth table(s) saved")

    # Shareholding
    emit("📡  Shareholding …")
    shp_data = p.parse_shareholding(soup)
    for period in ("quarterly", "yearly"):
        for row in shp_data.get(period, {}).get("rows", []):
            if not row["expandable"]:
                continue
            cls     = row["meta"].get("classification", "")
            payload = scraper.fetch_shareholders(company_id, cls, period, session, page_url=resp.url)
            if payload:
                p.merge_shareholder_rows(shp_data, cls, period, payload)
    storage.save_shareholding(company_id, shp_data)
    emit("     💾  Shareholding saved")

    # Documents (Analyse Documents feature) — register latest Annual Report link + About text
    emit("📡  Documents …")
    annual_report = p.parse_annual_report_link(soup)
    if annual_report:
        storage.save_document(company_id, "annual_report", annual_report["label"], annual_report["url"])
        emit(f"     💾  Annual report registered: {annual_report['label']}")
    else:
        emit("     ⚠️  No annual report link found")

    about = p.parse_about(soup)
    if about:
        storage.save_about(company_id, about)
        emit(f"     💾  About text saved ({len(about)} chars)")
    else:
        emit("     ⚠️  No About text found")

    commentary_html = scraper.fetch_commentary(company_id, session, page_url=resp.url)
    if commentary_html:
        commentary = p.parse_commentary(commentary_html)
        if commentary.get("about"):
            storage.save_about(company_id, commentary["about"])
        if commentary.get("key_points"):
            storage.save_key_points(company_id, commentary["key_points"])
            emit(f"     💾  Key Points saved ({len(commentary['key_points'])} chars)")
        else:
            emit("     ⚠️  No Key Points found in commentary")
    else:
        emit("     ⚠️  Key Points unavailable — session may not be logged in (check cookies in ⚙️ Settings)")

    storage.log_done(symbol)
    emit(f"\n✅  {symbol} scrape complete!")
    return True


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📈 MyScreener")
    st.markdown("---")
    page = st.radio(
        "Navigate",
        ["📊 Dashboard", "🔍 Stock Viewer", "🧮 Screener / Filters", "🧾 Analyse Documents",
         "➕ Scrape Stock", "🗑️ Delete Stock", "⚙️ Settings"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    all_stocks = storage.get_all_stocks()
    stats      = storage.get_scrape_stats()
    st.caption(
        f"**{len(all_stocks)}** stocks &nbsp;·&nbsp; "
        f"✅ {stats.get('done',0)} &nbsp;·&nbsp; "
        f"❌ {stats.get('error',0)}"
    )
    st.caption(f"`{config.DB_PATH}`")


# ═════════════════════════════════════════════════════════════════════════════
# PAGE: Dashboard
# ═════════════════════════════════════════════════════════════════════════════
if page == "📊 Dashboard":
    st.title("📊 Dashboard")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Stocks",  len(all_stocks))
    c2.metric("✅ Done",        stats.get("done", 0))
    c3.metric("❌ Errors",      stats.get("error", 0))
    c4.metric("🔄 In Progress", stats.get("in_progress", 0))

    if not all_stocks:
        st.info("No stocks yet. Use **➕ Scrape Stock** to add one.")
        st.stop()

    st.markdown("---")
    df_all = pd.DataFrame(all_stocks)

    # Search/filter
    search = st.text_input("🔎 Filter", placeholder="Search by symbol or name …")
    df_show = df_all.copy()
    if search:
        mask = (
            df_show["symbol"].str.contains(search, case=False, na=False) |
            df_show["name"].str.contains(search, case=False, na=False)
        )
        df_show = df_show[mask]

    show_cols = [c for c in ["symbol","name","sector","industry","is_consolidated","last_scraped"] if c in df_show.columns]
    df_disp = df_show[show_cols].copy()
    if "is_consolidated" in df_disp.columns:
        df_disp["is_consolidated"] = df_disp["is_consolidated"].map({1:"✔", 0:"✗"})
    df_disp = df_disp.rename(columns={
        "symbol":"Symbol","name":"Name","sector":"Sector",
        "industry":"Industry","is_consolidated":"Consol.","last_scraped":"Last Scraped",
    })
    st.dataframe(df_disp, use_container_width=True, height=400)
    st.caption(f"Showing {len(df_disp)} / {len(all_stocks)} stocks")

    if len(all_stocks) > 1:
        ch1, ch2 = st.columns(2)
        with ch1:
            st.subheader("Sector Distribution")
            sc = df_all["sector"].value_counts().reset_index()
            sc.columns = ["Sector","Count"]
            fig = go.Figure(go.Pie(labels=sc["Sector"], values=sc["Count"],
                                   hole=0.4, textinfo="label+percent"))
            fig.update_layout(height=340, margin=dict(t=10,b=10))
            st.plotly_chart(fig, use_container_width=True)
        with ch2:
            st.subheader("Industry Distribution")
            ic = df_all["industry"].value_counts().head(12).reset_index()
            ic.columns = ["Industry","Count"]
            fig2 = px.bar(ic, x="Count", y="Industry", orientation="h", height=340)
            fig2.update_layout(margin=dict(t=10,b=10), yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig2, use_container_width=True)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE: Stock Viewer
# ═════════════════════════════════════════════════════════════════════════════
elif page == "🔍 Stock Viewer":
    st.title("🔍 Stock Viewer")

    if not all_stocks:
        st.warning("No stocks in DB yet.")
        st.stop()

    # ── Selector ──────────────────────────────────────────────────────────────
    symbols = sorted([s["symbol"] for s in all_stocks])
    col_s, col_i = st.columns([2, 5])
    with col_s:
        search_s  = st.text_input("🔎 Filter symbol", key="viewer_search")
        filtered  = [s for s in symbols if search_s.upper() in s] if search_s else symbols
        selected  = st.selectbox("Stock", filtered, key="viewer_select")

    stock_row  = next((s for s in all_stocks if s["symbol"] == selected), None)
    if not stock_row:
        st.stop()

    company_id = stock_row["company_id"]

    with col_i:
        st.markdown(f"### {stock_row.get('name', selected)}")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Symbol",   stock_row.get("symbol","–"))
        m2.metric("Sector",   (stock_row.get("sector","–") or "–")[:18])
        m3.metric("Industry", (stock_row.get("industry","–") or "–")[:18])
        m4.metric("Consol.",  "✔" if stock_row.get("is_consolidated") else "✗")
        m5.metric("Scraped",  str(stock_row.get("last_scraped","–") or "–")[:16])

    # Quick actions
    qa1, qa2, qa3 = st.columns([1,1,3])
    with qa1:
        rescrape_mode = st.selectbox(
            "Mode", ["auto", "consolidated", "standalone"],
            format_func=lambda x: {"auto": "🔄 Auto", "consolidated": "📊 Consol.", "standalone": "📄 Standalone"}[x],
            key="rescrape_mode", label_visibility="collapsed",
        )
    with qa2:
        if st.button("🔄 Re-scrape", key="rescrape_btn"):
            log_ph = st.empty()
            with st.spinner(f"Scraping {selected} …"):
                ok = scrape_and_save(selected, log_ph, mode=rescrape_mode)
            (st.success if ok else st.error)(f"{'✅ Done' if ok else '❌ Failed'}: {selected}")
            if ok:
                st.rerun()
    with qa3:
        if st.button("🗑️ Delete", key="del_viewer_btn"):
            delete_stock_data(selected)
            st.success(f"{selected} deleted.")
            st.rerun()

    st.markdown("---")

    render_parameters(company_id)
    st.markdown("---")

    # ── Tabs ──────────────────────────────────────────────────────────────────
    tab_labels = ["📌 Ratios"] + [t for _, t in SECTIONS] + ["👥 Shareholding"]
    tabs       = st.tabs(tab_labels)

    # ── Tab 0 : Ratios ────────────────────────────────────────────────────────
    with tabs[0]:
        ratios = storage.get_latest_ratios(company_id)
        if not ratios:
            st.info("No ratio data saved.")
        else:
            DEFAULT_KEYS = {"Market Cap","Current Price","High / Low","Stock P/E",
                            "Book Value","Dividend Yield","ROCE","ROE","Face Value"}
            default_r = {k:v for k,v in ratios.items() if k in DEFAULT_KEYS}
            quick_r   = {k:v for k,v in ratios.items() if k not in DEFAULT_KEYS}

            if default_r:
                st.markdown("**Core Ratios**")
                cols = st.columns(min(len(default_r), 5))
                for i, (k, v) in enumerate(default_r.items()):
                    val_str = f"{v[0]} / {v[1]}" if isinstance(v, list) else str(v) if v is not None else "–"
                    cols[i % 5].metric(k, val_str)

            if quick_r:
                st.markdown("**Custom / Quick Ratios**")
                qdf = pd.DataFrame(
                    [{"Ratio": k, "Value": str(v) if v is not None else "–"}
                     for k, v in quick_r.items()]
                ).set_index("Ratio")
                # Show as cards in 3 columns
                items = list(quick_r.items())
                chunk = max(1, (len(items)+2)//3)
                c1, c2, c3 = st.columns(3)
                for col_widget, chunk_items in zip(
                    [c1, c2, c3],
                    [items[:chunk], items[chunk:2*chunk], items[2*chunk:]]
                ):
                    with col_widget:
                        for k, v in chunk_items:
                            val_str = str(v) if v is not None else "–"
                            col_widget.metric(k, val_str)

    # ── Tabs 1–5 : Financial tables ───────────────────────────────────────────
    for i, (section_id, title) in enumerate(SECTIONS):
        with tabs[i + 1]:
            st.markdown(f"### {title}")
            render_financial_section(section_id, title, company_id)

    # ── Tab 6 : Shareholding ──────────────────────────────────────────────────
    with tabs[-1]:
        st.markdown("### 👥 Shareholding Pattern")
        conn    = storage.get_connection()
        shp_row = conn.execute(
            "SELECT data FROM shareholding WHERE company_id=? ORDER BY scraped_at DESC LIMIT 1",
            (company_id,)
        ).fetchone()

        if not shp_row:
            st.info("No shareholding data saved.")
        else:
            shp_data = json.loads(shp_row["data"])

            for period in ("quarterly", "yearly"):
                sub     = shp_data.get(period, {})
                headers = sub.get("headers", [])
                rows_sh = sub.get("rows", [])

                st.markdown(f"#### {period.capitalize()}")
                if not rows_sh:
                    st.caption("No data.")
                    continue

                # Full table incl. children
                df_shp = table_to_df(sub)
                st.dataframe(df_shp, use_container_width=True,
                             height=min(80+len(df_shp)*33, 450))

                # Per-category expanders
                exp_sh = [r for r in rows_sh if r.get("children")]
                if exp_sh:
                    st.markdown(f"**Expanded Detail ({period})**")
                    for row in exp_sh:
                        lbl      = row.get("label","").strip()
                        children = row.get("children",[])
                        with st.expander(f"▸  {lbl}  —  {len(children)} entities"):
                            c_recs = []
                            for child in children:
                                c_rec = {"Entity": child.get("label","")}
                                for j, h in enumerate(headers):
                                    vals = child.get("values",[])
                                    c_rec[h] = vals[j] if j < len(vals) else ""
                                c_recs.append(c_rec)
                            cdf = pd.DataFrame(c_recs).set_index("Entity")
                            st.dataframe(cdf, use_container_width=True)

                # Trend chart
                fig_sh = go.Figure()
                for row in rows_sh:
                    lbl_sh   = row.get("label","").replace(" +","").strip()
                    vals_num = to_numeric_series(row.get("values",[]))
                    if any(v is not None for v in vals_num):
                        fig_sh.add_trace(go.Scatter(
                            x=headers, y=vals_num,
                            mode="lines+markers", name=lbl_sh, line=dict(width=2)
                        ))
                if fig_sh.data:
                    fig_sh.update_layout(
                        title=f"Holding % — {period}",
                        height=300, margin=dict(t=30,b=40),
                        xaxis_tickangle=-45,
                        legend=dict(orientation="h", y=-0.45),
                        hovermode="x unified",
                    )
                    st.plotly_chart(fig_sh, use_container_width=True)

                st.markdown("---")


# ═════════════════════════════════════════════════════════════════════════════
# PAGE: Screener / Filters
# ═════════════════════════════════════════════════════════════════════════════
elif page == "🧮 Screener / Filters":
    st.title("🧮 Screener / Filters")
    st.markdown(
        "Pick any combination of screening parameters and/or raw ratios to filter on. "
        "**All filters are optional** — leave a field's min/max blank to not constrain it. "
        "Stocks missing a value for a chosen field are kept (not excluded) rather than dropped."
    )

    if not all_stocks:
        st.warning("No stocks in DB yet.")
        st.stop()

    fields_by_group = sf.get_filter_fields(all_stocks)

    selected_fields: list[str] = []
    fcol1, fcol2 = st.columns(2)
    with fcol1:
        sel_params = st.multiselect(
            "Parameter fields", fields_by_group["Parameters"],
            format_func=lambda x: x.removeprefix(sf.PARAM_PREFIX),
        )
        selected_fields += sel_params
    with fcol2:
        sel_ratios = st.multiselect(
            "Ratio fields", fields_by_group["Ratios"],
            format_func=lambda x: x.removeprefix(sf.RATIO_PREFIX),
        )
        selected_fields += sel_ratios

    filters: dict[str, tuple[float | None, float | None]] = {}
    if selected_fields:
        st.markdown("##### Set optional min / max for each selected field")
        for field in selected_fields:
            label = field.removeprefix(sf.PARAM_PREFIX).removeprefix(sf.RATIO_PREFIX)
            c1, c2, c3 = st.columns([3, 1, 1])
            with c1:
                st.markdown(f"**{label}**")
            with c2:
                lo_str = st.text_input("Min", key=f"min_{field}", label_visibility="collapsed",
                                        placeholder="Min")
            with c3:
                hi_str = st.text_input("Max", key=f"max_{field}", label_visibility="collapsed",
                                        placeholder="Max")
            lo = float(lo_str) if lo_str.strip() else None
            hi = float(hi_str) if hi_str.strip() else None
            if lo is not None or hi is not None:
                filters[field] = (lo, hi)

    st.markdown("---")
    run = st.button("🚀 Run Screener", type="primary")

    if run:
        with st.spinner("Computing parameters & ratios for all stocks …"):
            df_full = sf.build_dataset(all_stocks)
        df_result = sf.apply_filters(df_full, filters) if filters else df_full
        st.session_state["screener_result"] = df_result

    if "screener_result" in st.session_state:
        df_result = st.session_state["screener_result"]
        st.success(f"**{len(df_result)}** / {len(all_stocks)} stocks match.")

        show_cols = ["symbol", "name", "sector", "industry"] + selected_fields
        show_cols = [c for c in show_cols if c in df_result.columns]
        rename_map = {c: c.removeprefix(sf.PARAM_PREFIX).removeprefix(sf.RATIO_PREFIX) for c in show_cols}
        st.dataframe(
            df_result[show_cols].rename(columns=rename_map) if show_cols else df_result,
            use_container_width=True, height=450,
        )

        csv_bytes = df_result.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Export to CSV", data=csv_bytes,
            file_name="screener_results.csv", mime="text/csv",
        )


# ═════════════════════════════════════════════════════════════════════════════
# PAGE: Analyse Documents
# ═════════════════════════════════════════════════════════════════════════════
elif page == "🧾 Analyse Documents":
    st.title("🧾 Analyse documents")
    st.markdown(
        "Content registered from each stock's page: the **Documents → Annual reports** PDF link "
        "and the full **About** description (the text shown behind \"Read more\"). "
        "More document types and analysis sub-features will be added here over time."
    )

    if not all_stocks:
        st.warning("No stocks in DB yet.")
        st.stop()

    symbols_ad = sorted([s["symbol"] for s in all_stocks])
    ad_col1, ad_col2 = st.columns([2, 5])
    with ad_col1:
        ad_search   = st.text_input("Filter symbol", key="ad_search")
        ad_filtered = [s for s in symbols_ad if ad_search.upper() in s] if ad_search else symbols_ad
        ad_selected = st.selectbox("Stock", ad_filtered, key="ad_select")

    ad_stock = next((s for s in all_stocks if s["symbol"] == ad_selected), None)
    if not ad_stock:
        st.stop()
    ad_company_id = ad_stock["company_id"]

    with ad_col2:
        st.markdown(f"### {ad_stock.get('name', ad_selected)}")
        if st.button("🔄 Register / refresh documents", key="ad_register_btn"):
            with st.spinner(f"Fetching Documents section for {ad_selected} …"):
                ok, msg = register_documents(ad_selected)
            (st.success if ok else st.error)(msg)
            if ok:
                st.rerun()

    st.markdown("---")

    docs = storage.get_documents(ad_company_id)
    annual_report = next((d for d in docs if d["doc_type"] == "annual_report"), None)

    st.markdown("##### 📄 Annual report")
    if annual_report:
        st.markdown(f"**{annual_report['label']}**")
        st.link_button("Open PDF", annual_report["url"])
        st.caption(f"Registered at: {annual_report['registered_at'][:19]}  ·  {annual_report['url']}")
    else:
        st.info(
            "No annual report registered yet. Click **🔄 Register / refresh documents** above, "
            "or re-scrape the stock — registration also happens automatically during scraping."
        )

    st.markdown("---")

    st.markdown("##### ℹ️ About")
    about_text = storage.get_about(ad_company_id)
    if about_text:
        st.markdown(about_text)
        st.caption(f"{len(about_text)} characters")
    else:
        st.info(
            "No About text registered yet. Click **🔄 Register / refresh documents** above, "
            "or re-scrape the stock — registration also happens automatically during scraping."
        )

    st.markdown("---")

    st.markdown("##### 🔑 Key points  (full \"Read More\" content)")
    key_points_text = storage.get_key_points(ad_company_id)
    if key_points_text:
        st.markdown(key_points_text)
        st.caption(f"{len(key_points_text)} characters")
    else:
        st.info(
            "No Key Points registered yet. This content requires a **logged-in** screener.in "
            "session — make sure `sessionid` / `csrftoken` in ⚙️ Settings are from an active, "
            "logged-in browser session, then click **🔄 Register / refresh documents** above."
        )

    st.markdown("---")

    st.markdown("##### 🤖 AI analyser  (OpenAI)")
    if not analyser.is_configured():
        st.warning(
            "AI Analyser isn't configured yet. Install the `openai` package "
            "(`pip install openai`) and set `OPENAI_API_KEY` in `.env`, "
            f"then restart the app. Model in use: `{config.OPENAI_MODEL}`."
        )
    else:
        use_web = st.checkbox("Allow live web search", value=True, key="ad_use_web")

        if config.ANALYSER_QUESTIONS:
            st.markdown("**Predetermined questions**")
            st.caption(
                "Each question sends only the Annual Report PDF pages matching its keyword "
                f"filter (default: {', '.join(config.ANALYSER_PDF_KEYWORDS)}) to keep the "
                "request small and cheap."
            )
            for i, pq in enumerate(config.ANALYSER_QUESTIONS):
                cached = storage.get_analyser_answer(ad_company_id, pq)
                with st.container(border=True):
                    pq_col1, pq_col2 = st.columns([5, 1])
                    with pq_col1:
                        st.markdown(f"**{pq}**")
                    with pq_col2:
                        clicked = st.button(
                            "🔄 Refresh" if cached else "▶️ Ask",
                            key=f"ad_pq_btn_{i}",
                        )
                    if clicked:
                        with st.spinner("Asking OpenAI …"):
                            answer = analyser.ask_question(ad_company_id, pq, use_web_search=use_web)
                        storage.save_analyser_answer(ad_company_id, pq, answer, config.OPENAI_MODEL)
                        cached = storage.get_analyser_answer(ad_company_id, pq)
                    if cached:
                        st.markdown(cached["answer"])
                        st.caption(f"Model: {cached['model']}  ·  Answered: {cached['created_at'][:19]}")
        else:
            st.caption(
                "No predetermined questions configured yet — add them to "
                "`config.ANALYSER_QUESTIONS`. In the meantime, ask an ad-hoc question below."
            )

        st.markdown("**Ask a question**")
        ad_question = st.text_area("Question", key="ad_question", label_visibility="collapsed",
                                    placeholder="e.g. What is the company's competitive moat?")
        if st.button("🚀 Ask", key="ad_ask_btn") and ad_question.strip():
            with st.spinner("Asking OpenAI …"):
                answer = analyser.ask_question(ad_company_id, ad_question.strip(), use_web_search=use_web)
            st.session_state["ad_adhoc_answer"] = (ad_question.strip(), answer)
        if "ad_adhoc_answer" in st.session_state:
            q, a = st.session_state["ad_adhoc_answer"]
            st.markdown(f"**Q: {q}**")
            st.markdown(a)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE: Scrape Stock
# ═════════════════════════════════════════════════════════════════════════════
elif page == "➕ Scrape Stock":
    st.title("➕ Scrape / Refresh Stock")
    st.markdown(
        "Enter an NSE/BSE symbol. All sections including expanded `+` sub-rows are fetched. "
        "If the stock already exists it will be **replaced** with fresh data."
    )

    col1, col2 = st.columns([3,1])
    with col1:
        symbol_input = st.text_input(
            "Stock Symbol",
            placeholder="e.g. INFY, TCS, DIVISLAB, APS",
        ).strip().upper()
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        scrape_btn = st.button("🚀 Fetch & Save", use_container_width=True, type="primary")

    mode_opt = st.radio(
        "Data mode",
        options=["auto", "consolidated", "standalone"],
        format_func=lambda x: {
            "auto": "🔄 Auto (consolidated → standalone fallback)",
            "consolidated": "📊 Consolidated only",
            "standalone": "📄 Standalone only",
        }[x],
        horizontal=True,
        index=0,
    )

    debug_scrape = st.checkbox(
        "🐛 Save raw HTML/JSON for debugging (writes to debug_scrapes/<SYMBOL>/)",
        value=False,
        key="debug_scrape_chk",
    )

    if symbol_input:
        existing = next((s for s in all_stocks if s["symbol"] == symbol_input), None)
        if existing:
            st.warning(
                f"⚠️ **{symbol_input}** already in DB "
                f"(last scraped: {str(existing.get('last_scraped','?'))[:19]}). "
                f"Will be replaced."
            )
        else:
            st.info(f"**{symbol_input}** not in DB – will be added fresh.")

    if scrape_btn and symbol_input:
        log_area = st.empty()
        with st.spinner(f"Scraping {symbol_input} …"):
            ok = scrape_and_save(symbol_input, log_area, mode=mode_opt, debug=debug_scrape)
        if ok:
            st.success(f"✅ {symbol_input} saved! Go to **🔍 Stock Viewer** to explore.")
            st.balloons()
        else:
            st.error("❌ Scrape failed. Check the log above and verify cookies in ⚙️ Settings.")

    # ── Bulk scrape ───────────────────────────────────────────────────────────
    st.markdown("---")
    with st.expander("📋 Bulk Scrape – multiple symbols at once"):
        bulk_text = st.text_area(
            "Symbols (comma or newline separated)",
            placeholder="INFY\nTCS\nRELIANCE\nHDFCBANK",
            height=120,
        )
        bulk_mode = st.radio(
            "Data mode",
            options=["auto", "consolidated", "standalone"],
            format_func=lambda x: {"auto": "🔄 Auto", "consolidated": "📊 Consolidated only", "standalone": "📄 Standalone only"}[x],
            horizontal=True, index=0, key="bulk_mode",
        )
        bulk_btn = st.button("🚀 Scrape All", key="bulk_btn", type="primary")

        if bulk_btn and bulk_text:
            raw_syms   = re.split(r"[,\n\r]+", bulk_text)
            syms_list  = [s.strip().upper() for s in raw_syms if s.strip()]
            prog_bar   = st.progress(0)
            status_ph  = st.empty()
            ok_cnt = fail_cnt = 0
            for idx, sym in enumerate(syms_list):
                status_ph.info(f"[{idx+1}/{len(syms_list)}] Scraping **{sym}** …")
                log_ph = st.empty()
                if scrape_and_save(sym, log_ph, mode=bulk_mode):
                    ok_cnt += 1
                else:
                    fail_cnt += 1
                prog_bar.progress((idx+1)/len(syms_list))
            status_ph.success(f"✅ Done: {ok_cnt} succeeded, {fail_cnt} failed.")


# ═════════════════════════════════════════════════════════════════════════════
# PAGE: Delete Stock
# ═════════════════════════════════════════════════════════════════════════════
elif page == "🗑️ Delete Stock":
    st.title("🗑️ Delete Stock Data")

    if not all_stocks:
        st.info("Database is empty.")
        st.stop()

    # ── Single delete ─────────────────────────────────────────────────────────
    st.markdown("### Delete a Single Stock")
    col1, col2 = st.columns([3,1])
    with col1:
        del_symbol = st.selectbox("Stock", sorted([s["symbol"] for s in all_stocks]))
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        del_btn = st.button("🗑️ Delete", use_container_width=True, type="primary")

    # Preview rows
    s   = next((x for x in all_stocks if x["symbol"] == del_symbol), {})
    cid = s.get("company_id")
    if cid:
        conn  = storage.get_connection()
        r_cnt = conn.execute("SELECT COUNT(*) FROM ratios           WHERE company_id=?", (cid,)).fetchone()[0]
        f_cnt = conn.execute("SELECT COUNT(*) FROM financial_tables WHERE company_id=?", (cid,)).fetchone()[0]
        h_cnt = conn.execute("SELECT COUNT(*) FROM shareholding     WHERE company_id=?", (cid,)).fetchone()[0]
        col_p, _ = st.columns([2,3])
        with col_p:
            st.markdown(f"**{s.get('name','?')}**")
            st.table(pd.DataFrame([
                {"Table":"stocks",           "Rows":1},
                {"Table":"ratios",           "Rows":r_cnt},
                {"Table":"financial_tables", "Rows":f_cnt},
                {"Table":"shareholding",     "Rows":h_cnt},
                {"Table":"scrape_log",       "Rows":1},
            ]).set_index("Table"))

    if del_btn:
        st.success(delete_stock_data(del_symbol))
        st.rerun()

    # ── Multi delete ──────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### Delete Multiple Stocks")
    multi_del = st.multiselect("Select stocks", sorted([s["symbol"] for s in all_stocks]))
    if multi_del and st.button(f"🗑️ Delete {len(multi_del)} stock(s)"):
        for sym in multi_del:
            delete_stock_data(sym)
        st.success(f"Deleted: {', '.join(multi_del)}")
        st.rerun()

    # ── Wipe all ──────────────────────────────────────────────────────────────
    st.markdown("---")
    with st.expander("⚠️ Danger Zone – Wipe Entire Database"):
        st.error("Permanently deletes **all** data.")
        confirm = st.text_input("Type `DELETE ALL` to confirm", key="wipe_confirm")
        if st.button("💣 Wipe Database"):
            if confirm == "DELETE ALL":
                conn = storage.get_connection()
                for tbl in ["ratios","financial_tables","shareholding","scrape_log","stocks"]:
                    conn.execute(f"DELETE FROM {tbl}")
                conn.commit()
                st.success("✅ Database wiped.")
                st.rerun()
            else:
                st.error("Text didn't match – nothing deleted.")


# ═════════════════════════════════════════════════════════════════════════════
# PAGE: Settings
# ═════════════════════════════════════════════════════════════════════════════
elif page == "⚙️ Settings":
    st.title("⚙️ Settings")

    # ── Cookies ───────────────────────────────────────────────────────────────
    st.markdown("### 🍪 screener.in Cookies")
    st.markdown(
        "Open [screener.in](https://www.screener.in) → **F12** → "
        "**Application** → **Cookies** → copy the two values below."
    )
    c1, c2 = st.columns(2)
    with c1:
        new_sid  = st.text_input("sessionid", value=config.COOKIES.get("sessionid",""), type="password")
    with c2:
        new_csrf = st.text_input("csrftoken",  value=config.COOKIES.get("csrftoken",""),  type="password")

    cc1, cc2 = st.columns([1,1])
    with cc1:
        if st.button("💾 Save Cookies"):
            cfg_path = Path(__file__).parent / "config.py"
            text = cfg_path.read_text()
            text = re.sub(r'"sessionid":\s*"[^"]*"', f'"sessionid": "{new_sid}"',  text)
            text = re.sub(r'"csrftoken":\s*"[^"]*"',  f'"csrftoken":  "{new_csrf}"', text)
            cfg_path.write_text(text)
            config.COOKIES["sessionid"] = new_sid
            config.COOKIES["csrftoken"] = new_csrf
            st.success("✅ Cookies saved to config.py")
    with cc2:
        if st.button("🔌 Test Connection"):
            with st.spinner("Testing …"):
                try:
                    sess = scraper.build_session()
                    r    = sess.get(f"{config.BASE_URL}/company/DIVISLAB/consolidated/", timeout=10)
                    if r.status_code == 200 and "company-info" in r.text:
                        st.success(f"✅ Connected OK (HTTP {r.status_code})")
                    else:
                        st.error(f"❌ HTTP {r.status_code} – cookies may be expired.")
                except Exception as exc:
                    st.error(f"❌ {exc}")

    # ── DB stats ──────────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 🗄️ Database Info")
    db_path = Path(config.DB_PATH)
    if db_path.exists():
        size_kb = db_path.stat().st_size / 1024
        st.code(f"Path : {db_path.resolve()}\nSize : {size_kb:.1f} KB")
    if stats:
        st.table(pd.DataFrame(
            [{"Status": k, "Count": v} for k, v in stats.items()]
        ).set_index("Status"))

    # ── Scrape log ────────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 📋 Scrape Log  (last 100)")
    conn     = storage.get_connection()
    log_rows = conn.execute(
        "SELECT symbol, status, message, started_at, finished_at "
        "FROM scrape_log ORDER BY COALESCE(finished_at,started_at) DESC LIMIT 100"
    ).fetchall()
    if log_rows:
        df_log = pd.DataFrame([dict(r) for r in log_rows])
        def _style(val):
            if val == "done":   return "color:green;font-weight:bold"
            if val == "error":  return "color:red;font-weight:bold"
            return "color:orange"
        st.dataframe(
            df_log.style.applymap(_style, subset=["status"]),
            use_container_width=True, height=380,
        )
    else:
        st.info("No log entries yet.")
