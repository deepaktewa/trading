import streamlit as st
import pandas as pd
import numpy as np
import trading_recommendations as tr
import os
import time
import notifier

st.set_page_config(page_title="Fantastic Indicator Dashboard", layout="wide")

st.title("Fantastic Indicator Dashboard")

# --- Constants ---
CACHE_DIR = "cached_results"
REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
HIST_FILE = os.path.join(CACHE_DIR, "fantastic_indicator_history.csv")
HL_HIST_FILE = os.path.join(CACHE_DIR, "52WkHL_history.csv")
ENV_HIST_FILE = os.path.join(CACHE_DIR, "envelope_history.csv")
SUPER_HIST_FILE = os.path.join(CACHE_DIR, "super_strategy_history.csv")
RSI20_HIST_FILE = os.path.join(CACHE_DIR, "rsi_20_history.csv")
BB_HIST_FILE = os.path.join(CACHE_DIR, "bb_strategy_history.csv")
KV_HIST_FILE = os.path.join(CACHE_DIR, "knoxville_history.csv")
SMA_HIST_FILE = os.path.join(CACHE_DIR, "sma_strategy_history.csv")

# --- Stock Groups ---
SUPER_45 = [
    "WHIRLPOOL", "SANOFI", "COLPAL", "BATAINDIA", "KANSAINER", "HAVELLS", "TCS", "PGHH",
    "BAJAJ-AUTO", "GLAXO", "GILLETTE", "PAGEIND", "AKZOINDIA", "AMBUJACEM", "BAJAJHLDNG",
    "DABUR", "ITC", "HINDUNILVR", "PFIZER", "ABBOTINDIA", "ICICIPRULI", "WIPRO", "INFY",
    "NAM-INDIA", "HCLTECH", "ICICIGI", "PIDILITIND", "HDFCAMC", "ASIANPAINT", "BERGEPAINT",
    "ULTRACEMCO", "BAJFINANCE", "NESTLEIND", "ICICIBANK", "KOTAKBANK", "HDFCLIFE",
    "BAJAJFINSV", "AXISBANK", "MARICO", "TITAN", "HDFCBANK", "NIFTYBEES", "BANKBEES"
]

GOOD_45 = [
    "RELAXO", "FINCABLES", "SYMPHONY", "TEAMLEASE", "SFL", "RAJESHEXPO", "CERA", "TASTYBITE",
    "HONAUT", "SIS", "VGUARD", "SUNTV", "OFSS", "BAYERCROP", "TTKPRESTIG", "VIPIND", "JCHAC",
    "KANSAINER", "KAJARIACER", "VINATIORGA", "CAPLIPOINT", "GODREJCP", "FINEORG", "DIXON",
    "KEI", "ERIS", "ASTRAZEN", "AVANTIFEED", "PGHL", "LALPATHLAB", "BOSCHLTD", "MOTILALOFS",
    "3MINDIA", "UJJIVANSFB", "TVSMOTOR", "HEROMOTOCO", "RADICO", "EICHERMOT", "POLYCAB", "MCX"
]

# --- Sidebar ---
st.sidebar.header("Controls")
force_scan = st.sidebar.checkbox("Force Scan (Full Update)", value=False, help="If checked, skips daily optimization and re-calculates signals from the earliest cached data for each stock.")

st.sidebar.divider()
st.sidebar.header("Global Date Filter")

# Manage Date State
if 'start_date' not in st.session_state:
    st.session_state.start_date = (pd.Timestamp.now() - pd.DateOffset(months=3)).date()
if 'end_date' not in st.session_state:
    st.session_state.end_date = pd.Timestamp.now().date()

# Quick Action Buttons
col1, col2 = st.sidebar.columns(2)
if col1.button("Reset (3M)", use_container_width=True):
    st.session_state.start_date = (pd.Timestamp.now() - pd.DateOffset(months=3)).date()
    st.session_state.end_date = pd.Timestamp.now().date()
    st.rerun()

if col2.button("Select All", use_container_width=True):
    st.session_state.start_date = pd.to_datetime("2024-01-01").date()
    st.session_state.end_date = pd.Timestamp.now().date() + pd.Timedelta(days=1)
    st.rerun()

# --- Signal Options Extraction ---
all_signal_types = []
if os.path.exists(REC_FILE):
    try:
        tmp_rec = pd.read_csv(REC_FILE)
        signal_cols = [c for c in tmp_rec.columns if c.endswith('_Signal')]
        found_signals = set()
        for col in signal_cols:
            for s in tmp_rec[col].dropna().unique():
                s_str = str(s).strip()
                if s_str and s_str not in ("None", "nan", "HOLD"):
                    found_signals.add(s_str)
        all_signal_types = sorted(list(found_signals))
    except:
        pass

if not all_signal_types:
    all_signal_types = ["BUY", "SELL", "Low Line Buy", "Mid Line Buy"]

selected_signals = st.sidebar.multiselect("Filter by Signal Type", all_signal_types, help="Filters all tables to show only stocks that have at least one of these signals across any strategy.")

selected_dates = st.sidebar.date_input(
    "Filter by Buy Date Range",
    value=(st.session_state.start_date, st.session_state.end_date),
    help="Filters all strategy tables based on their respective Buy Date columns."
)

if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
    st.session_state.start_date, st.session_state.end_date = selected_dates



def filter_by_buy_date(df, date_col, range_tuple):
    if df.empty or len(range_tuple) != 2:
        return df
    
    if date_col not in df.columns:
        return df
    
    start, end = range_tuple
    df_copy = df.copy()
    
    # Ensure the date column is treated as date objects for comparison
    def parse_date(x):
        try:
            if pd.isna(x) or str(x).strip() in ['', 'NA', 'nan', 'None']:
                return None
            return pd.to_datetime(x, errors='coerce').date()
        except:
            return None
            
    df_copy['_filter_date'] = df_copy[date_col].apply(parse_date)
    
    # Filter rows within range (handling None/NaT)
    # If a row has no buy date, it's hidden when a date filter is active
    mask = (df_copy['_filter_date'] >= start) & (df_copy['_filter_date'] <= end)
    return df_copy[mask].drop(columns=['_filter_date'])

def render_strategy_summary(selected_ticker, rec_df):
    """
    Displays a horizontal bar of BUY/SELL signals from all strategies for a ticker.
    """
    if rec_df.empty or not selected_ticker:
        return
        
    # Standardize search: selected_ticker might be clean (TCS) or prefixed (NSE:TCS-EQ)
    clean_search = str(selected_ticker).replace("NSE:", "").replace("-EQ", "").strip()
    
    # Find matching row in rec_df
    # We look for a ticker that contains the clean_search string
    ticker_rec = rec_df[rec_df['Ticker'].astype(str).str.contains(clean_search)]
    
    if not ticker_rec.empty:
        row_rec = ticker_rec.iloc[0]
        strat_cols = [c for c in rec_df.columns if c.endswith('_Signal')]
        sigs = []
        for col in strat_cols:
            sig = row_rec[col]
            if pd.notna(sig) and str(sig).strip() not in ("", "None", "nan", "HOLD"):
                name = col.replace('_Signal', '')
                color = "green" if sig == "BUY" else "red" if sig == "SELL" else "gray"
                sigs.append(f"**{name}**: :{color}[{sig}]")
        
        if sigs:
            st.markdown(" | ".join(sigs))

def get_telegram_recommendation_tickers(target_cap, rec_data, master_df):
    start_date = pd.to_datetime("2024-01-01").date()
    end_date = pd.Timestamp.now().date()
    date_range = (start_date, end_date)

    strategies = [
        {"name": "Fantastic Strategy", "key": "fantastic", "signal_col": "Fantastic_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_Buy_From_CMP", "date_col": "Fantastic_Buy_Date"},
        {"name": "52 Week High Low", "key": "hl_strategy", "signal_col": "HighLow_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_low_From_CMP", "date_col": "HL_Low_Found_Date"},
        {"name": "Envelope Strategy", "key": "env_strategy", "signal_col": "Envelope_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_Buy_From_CMP", "date_col": "Envelope_Buy_Date"},
        {"name": "Super Strategy", "key": "super_strategy", "signal_col": "Super_Signal", "pct_52w": "Super_Pct_from_52W_High", "pct_cmp": "pct_buy_from_CMP", "date_col": "Super_Buy_Date"},
        {"name": "Bollinger Band", "key": "bb_strategy", "signal_col": "BB_Signal", "pct_52w": "BB_Pct_from_52W_High", "pct_cmp": "BB_Pct_Buy_From_CMP", "date_col": "BB_Buy_Date"},
        {"name": "SMA Strategy", "key": "sma_strategy", "signal_col": "SMA_Signal", "pct_52w": "SMA_Pct_from_52W_High", "pct_cmp": "SMA_Pct_Buy_From_CMP", "date_col": "SMA_Buy_Date"}
    ]

    rec_with_meta = rec_data.copy()
    rec_with_meta['_clean_t'] = rec_with_meta['Ticker'].astype(str).str.replace("NSE:", "", regex=False).str.replace("-EQ", "", regex=False).str.strip().str.upper()
    
    meta_df = master_df.copy()
    if 'scrip' in meta_df.columns:
        meta_df['_clean_m'] = meta_df['scrip'].astype(str).str.replace("NSE:", "", regex=False).str.replace("-EQ", "", regex=False).str.strip().str.upper()
    else:
        meta_df['_clean_m'] = ""

    rec_full = rec_with_meta.merge(meta_df, left_on='_clean_t', right_on='_clean_m', how='left')
    
    cap_thresholds = {"LC": -19, "MC": -29, "SC": -36}
    thresh = cap_thresholds.get(target_cap, -19)
    
    passed_tickers = set()

    for strat in strategies:
        s_col = strat['signal_col']
        if s_col not in rec_full.columns: continue
        
        df_strat = rec_full.copy()
        
        # We only care about rows where the strategy triggered a signal
        df_strat = df_strat[df_strat[s_col].notna() & (df_strat[s_col] != "")]
        if df_strat.empty: continue
        
        d_col = strat['date_col']
        if d_col in df_strat.columns:
            df_strat = filter_by_buy_date(df_strat, d_col, date_range)
        if df_strat.empty: continue

        # Fundamental Filters
        if 'Capitalization' in df_strat.columns:
            df_strat = df_strat[df_strat['Capitalization'].astype(str).str.strip().str.upper() == target_cap]
        
        if "Yearly All-Time High Sales (TTM)" in df_strat.columns:
            df_strat = df_strat[df_strat["Yearly All-Time High Sales (TTM)"].astype(str).str.strip().str.upper() == "TRUE"]
        
        # Net Profit TTM is "TRUE" or "FALSE", effectively skipping rows where it's neither.
        if "Yearly All-Time High Net Profit (TTM)" in df_strat.columns:
            df_strat = df_strat[df_strat["Yearly All-Time High Net Profit (TTM)"].astype(str).str.strip().str.upper().isin(["TRUE", "FALSE"])]
            
        if df_strat.empty: continue

        # Thresholds
        p52_col = strat['pct_52w']
        if p52_col in df_strat.columns:
            df_strat = df_strat[df_strat[p52_col].apply(notifier.clean_for_filt) <= thresh]
        
        pcmp_col = strat['pct_cmp']
        if pcmp_col in df_strat.columns:
            df_strat = df_strat[df_strat[pcmp_col].apply(notifier.clean_for_filt) <= 5]

        if not df_strat.empty:
            # Add passing tickers
            passed_tickers.update(df_strat['_clean_t'].tolist())

    return list(passed_tickers)

def run_telegram_reports(token, chat_id, rec_data, master_df):
    if not token or not chat_id:
        st.error("Please provide both Telegram Token and Chat ID.")
        return

    # 1. Global Date Filter
    # "Filter by Buy Date Range from 2024/01/01 – today"
    start_date = pd.to_datetime("2024-01-01").date()
    end_date = pd.Timestamp.now().date()
    date_range = (start_date, end_date)

    strategies = [
        {"name": "Fantastic Strategy", "key": "fantastic", "signal_col": "Fantastic_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_Buy_From_CMP", "date_col": "Fantastic_Buy_Date", "cols": ['Ticker', 'CS', 'Pct_From_52W_High', 'Pct_Buy_From_CMP', 'Fantastic_Signal', 'Fantastic_Buy_Date']},
        {"name": "52 Week High Low", "key": "hl_strategy", "signal_col": "HighLow_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_low_From_CMP", "date_col": "HL_Low_Found_Date", "cols": ['Ticker', 'CS', 'Pct_From_52W_High', 'Pct_low_From_CMP', 'HighLow_Signal', 'HL_Low_Found_Date']},
        {"name": "Envelope Strategy", "key": "env_strategy", "signal_col": "Envelope_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_Buy_From_CMP", "date_col": "Envelope_Buy_Date", "cols": ['Ticker', 'CS', 'Pct_From_52W_High', 'Pct_Buy_From_CMP', 'Envelope_Signal', 'Envelope_Buy_Date']},
        {"name": "Super Strategy", "key": "super_strategy", "signal_col": "Super_Signal", "pct_52w": "Super_Pct_from_52W_High", "pct_cmp": "pct_buy_from_CMP", "date_col": "Super_Buy_Date", "cols": ['Ticker', 'CS', 'Super_Signal', 'pct_buy_from_CMP', 'Super_Buy_Date', 'Super_Pct_from_52W_High']},
        {"name": "Bollinger Band", "key": "bb_strategy", "signal_col": "BB_Signal", "pct_52w": "BB_Pct_from_52W_High", "pct_cmp": "BB_Pct_Buy_From_CMP", "date_col": "BB_Buy_Date", "cols": ['Ticker', 'CS', 'BB_Pct_from_52W_High', 'BB_Signal', 'BB_Buy_Date', 'BB_Pct_Buy_From_CMP']},
        {"name": "SMA Strategy", "key": "sma_strategy", "signal_col": "SMA_Signal", "pct_52w": "SMA_Pct_from_52W_High", "pct_cmp": "SMA_Pct_Buy_From_CMP", "date_col": "SMA_Buy_Date", "cols": ['Ticker', 'CS', 'SMA_Signal', 'SMA_Pct_Buy_From_CMP', 'SMA_Pct_from_52W_High', 'SMA_Buy_Date']}
    ]

    # Pre-process rec_data (join with master_df to get filters)
    rec_with_meta = rec_data.copy()
    rec_with_meta['_clean_t'] = rec_with_meta['Ticker'].astype(str).str.replace("NSE:", "", regex=False).str.replace("-EQ", "", regex=False).str.strip().str.upper()
    
    # Fundamental Cols from Master (Clean scrip column too for robust merge)
    meta_df = master_df.copy()
    if 'scrip' in meta_df.columns:
        meta_df['_clean_m'] = meta_df['scrip'].astype(str).str.replace("NSE:", "", regex=False).str.replace("-EQ", "", regex=False).str.strip().str.upper()
    else:
        meta_df['_clean_m'] = ""

    rec_full = rec_with_meta.merge(meta_df, left_on='_clean_t', right_on='_clean_m', how='left')

    caps = ["LC", "MC", "SC"]
    cap_thresholds = {"LC": -19, "MC": -29, "SC": -36}

    report_count = 0
    progress_bar = st.progress(0)
    total_steps = len(strategies) * len(caps) * 2
    step = 0

    for strat in strategies:
        for cap in caps:
            for prof_val, prof_label in [("TRUE", "TRUE"), ("FALSE", "FALSE")]:
                step += 1
                progress_bar.progress(step / total_steps)
                
                # 1. Filter by Strategy Name and Signal Exist
                s_col = strat['signal_col']
                if s_col not in rec_full.columns: continue
                
                # Filter rows for this strategy (Don't apply signal filter as requested)
                df_strat = rec_full.copy()
                if df_strat.empty: continue
                
                # 2. Apply Date Filter (Global)
                d_col = strat['date_col']
                if d_col in df_strat.columns:
                    df_strat = filter_by_buy_date(df_strat, d_col, date_range)
                
                if df_strat.empty: continue

                # 3. Fundamental Filters
                # Capitalization
                df_strat = df_strat[df_strat['Capitalization'].astype(str).str.strip().str.upper() == cap]
                
                # Sales TTM = TRUE
                if "Yearly All-Time High Sales (TTM)" in df_strat.columns:
                    df_strat = df_strat[df_strat["Yearly All-Time High Sales (TTM)"].astype(str).str.strip().str.upper() == "TRUE"]
                
                # Profit TTM = prof_val
                if "Yearly All-Time High Net Profit (TTM)" in df_strat.columns:
                    df_strat = df_strat[df_strat["Yearly All-Time High Net Profit (TTM)"].astype(str).str.strip().str.upper() == prof_val]
                
                if df_strat.empty: continue

                # 4. Metric Thresholds
                # Pct_From_52W_High <= threshold
                p52_col = strat['pct_52w']
                thresh = cap_thresholds[cap]
                if p52_col in df_strat.columns:
                    df_strat = df_strat[df_strat[p52_col].apply(notifier.clean_for_filt) <= thresh]
                
                # Pct_Buy_From_CMP <= 5
                pcmp_col = strat['pct_cmp']
                if pcmp_col in df_strat.columns:
                    df_strat = df_strat[df_strat[pcmp_col].apply(notifier.clean_for_filt) <= 5]

                # Send Report (Even if empty, as requested by user)
                # Get Last Processed Date for the title
                real_date_col = strat['key'].capitalize() + "_Last_Processed_Date"
                if real_date_col not in df_strat.columns:
                    real_date_col = "Last_Processed_Date"
                    
                latest_date = "NA"
                if real_date_col in df_strat.columns:
                    try:
                        latest_date = pd.to_datetime(df_strat[real_date_col]).max().strftime('%Y-%m-%d')
                    except:
                        latest_date = str(df_strat[real_date_col].iloc[0]) if not df_strat.empty else "NA"

                report_title = f"{strat['name']} for {cap} TRUE {prof_label} | Date: {latest_date}"
                cols_to_show = [c for c in strat['cols'] if c in df_strat.columns]
                
                if notifier.send_telegram_report(token, chat_id, report_title, df_strat, cols_to_show):
                    report_count += 1
                    time.sleep(0.5) # Rate limit safety

    progress_bar.empty()
    if report_count > 0:
        st.sidebar.success(f"Sent {report_count} reports to Telegram!")
    else:
        st.sidebar.info("No matching signals found for reports.")
st.sidebar.divider()

if st.sidebar.button("🔬 Past Research", use_container_width=True):
    st.session_state.show_research = True
    st.rerun()

if st.sidebar.button("🔄 Sync Market Data", use_container_width=True, help="Updates data from 2021-01-01 for all already cached stocks."):
    with st.spinner("Syncing Market Data..."):
        try:
            tr.sync_all_cached_tickers()
            st.sidebar.success("✅ Sync Complete!")
            time.sleep(1)
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"❌ Sync Error: {e}")

if st.sidebar.button("Refresh All Strategies"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found. Please add gspread-creds.json and gspread2.json to the project folder.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found in Google Sheet.")
    else:
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         tr.clear_super_strategy_cache()
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         total = len(formatted_tickers)
         
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Scanning {ticker} ({i+1}/{total})")
             try:
                 tr.Fantastic_Indicator(ticker, verbose=False, force_refresh=force_scan)
                 tr.HighLow_Strategy(ticker, verbose=False, force_refresh=force_scan)
                 tr.Envelope_Strategy(ticker, verbose=False, force_refresh=force_scan)
                 tr.Super_Strategy(ticker, verbose=False, force_refresh=force_scan)
                 tr.RSI20_Strategy(ticker, verbose=False, force_refresh=force_scan)
                 tr.BB_Strategy(ticker, verbose=False, force_refresh=force_scan)
                 tr.Knoxville_Strategy(ticker, verbose=False, force_refresh=force_scan)
                 tr.SMA_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 print(f"Error {ticker}: {e}")
             prog_bar.progress((i+1)/total)
             
         status_txt.text("Complete")
         st.success("All Strategies Updated")
         time.sleep(1)
         st.rerun()

if st.sidebar.button("Refresh Fantastic Data"):
    with st.spinner("Scanning Market (Fantastic)..."):
        scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
        if scrips is None:
            st.sidebar.error("❌ Google Sheet credentials not found. Please add gspread-creds.json and gspread2.json to the project folder.")
        elif not scrips:
            st.sidebar.warning("⚠️ No tickers found in Google Sheet.")
        else:
             progress = st.progress(0)
             status = st.empty()
             for i, ticker in enumerate(scrips):
                status.text(f"Scanning {ticker}...")
                ft = ticker if ':' in ticker else f"NSE:{ticker}-EQ"
                try: tr.Fantastic_Indicator(ft, verbose=False, force_refresh=force_scan)
                except: pass
                progress.progress((i+1)/len(scrips))
             status.empty()
             progress.empty()
             st.success("Fantastic Scan Complete")
             time.sleep(1)
             st.rerun()

if st.sidebar.button("Refresh 52Wk High/Low"):
    with st.spinner("Scanning Market (52Wk HL)..."):
        scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
        if scrips is None:
            st.sidebar.error("❌ Google Sheet credentials not found. Please add gspread-creds.json and gspread2.json to the project folder.")
        elif not scrips:
            st.sidebar.warning("⚠️ No tickers found in Google Sheet.")
        else:
             progress = st.progress(0)
             status = st.empty()
             for i, ticker in enumerate(scrips):
                status.text(f"Scanning HL {ticker}...")
                ft = ticker if ':' in ticker else f"NSE:{ticker}-EQ"
                try: tr.HighLow_Strategy(ft, verbose=False, force_refresh=force_scan)
                except: pass
                progress.progress((i+1)/len(scrips))
             status.empty()
             progress.empty()
             st.success("High/Low Scan Complete")
             time.sleep(1)
             st.rerun()

if st.sidebar.button("Refresh Envelope Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found. Please add gspread-creds.json and gspread2.json to the project folder.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found in Google Sheet.")
    else:
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Scanning {ticker} ({i+1}/{len(formatted_tickers)})")
             try:
                 tr.Envelope_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 print(f"Error scanning {ticker}: {e}")
             
             prog_bar.progress((i+1)/len(formatted_tickers))
             
         status_txt.text("Saving results...")
             
         st.success("Envelope Scan Complete")
         time.sleep(1)
         st.rerun()

if st.sidebar.button("Refresh Super Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found. Please add gspread-creds.json and gspread2.json to the project folder.")
    else:
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         tr.clear_super_strategy_cache()
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         total = len(formatted_tickers)
         
         def update_progress(current, total):
             prog_bar.progress(current / total)
             status_txt.text(f"Super Scan: {current}/{total} tickers")

         try:
             tr.run_parallel_super(formatted_tickers, workers=8, force_refresh=force_scan, progress_callback=update_progress)
             st.success("Super Strategy Scan Complete (Parallel)")
         except Exception as e:
             st.sidebar.error(f"Error during parallel scan: {e}")
             
         time.sleep(1)
         st.rerun()

if st.sidebar.button("Refresh RSI-20 Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         tr.clear_super_strategy_cache()
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         total = len(formatted_tickers)
         
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"RSI-20 Scan {ticker} ({i+1}/{total})")
             try:
                 tr.RSI20_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 print(f"Error RSI20 {ticker}: {e}")
             prog_bar.progress((i+1)/total)
             
         status_txt.text("Done")
         st.success("RSI-20 Strategy Scan Complete")
         time.sleep(1)
         st.rerun()
if st.sidebar.button("Refresh Bollinger Band Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         total = len(formatted_tickers)
         
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"BB Scan {ticker} ({i+1}/{total})")
             try:
                 tr.BB_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 print(f"Error BB {ticker}: {e}")
             prog_bar.progress((i+1)/total)
             
         status_txt.text("Done")
         st.success("Bollinger Band Strategy Scan Complete")
         time.sleep(1)
         st.rerun()

if st.sidebar.button("Refresh Knoxville Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         total = len(formatted_tickers)
         
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Knoxville Scan {ticker} ({i+1}/{total})")
             try:
                 tr.Knoxville_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 print(f"Error KV {ticker}: {e}")
             prog_bar.progress((i+1)/total)
             
         status_txt.text("Done")
         st.success("Knoxville Strategy Scan Complete")
         time.sleep(1)
         st.rerun()

if st.sidebar.button("Refresh SMA Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         total = len(formatted_tickers)
         
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"SMA Scan {ticker} ({i+1}/{total})")
             try:
                 tr.SMA_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 print(f"Error SMA {ticker}: {e}")
             prog_bar.progress((i+1)/total)
             
         status_txt.text("Done")
         st.success("SMA Strategy Scan Complete")
         time.sleep(1)
         st.rerun()

@st.dialog("Current Status of Open Positions", width="large")
def show_open_positions():
    with st.spinner("Fetching data from Google Sheets..."):
        try:
            from oauth2client.service_account import ServiceAccountCredentials
            from gspread_pandas import Spread
            import pandas as pd
            
            scope = [
                "https://spreadsheets.google.com/feeds",
                "https://www.googleapis.com/auth/drive"
            ]
            creds = ServiceAccountCredentials.from_json_keyfile_name("gspread-creds.json", scope)
            spread = Spread("17WJDJkkHfgnGHq6QV8iXVvau1DEIk_frtXIh-BfBq9Q", sheet="Open Positions", creds=creds)
            df = spread.sheet_to_df(index=None)
            
            try:
                closed_spread = Spread("17WJDJkkHfgnGHq6QV8iXVvau1DEIk_frtXIh-BfBq9Q", sheet="Closed Positions", creds=creds)
                df_closed = closed_spread.sheet_to_df(index=None)
            except Exception:
                df_closed = pd.DataFrame()
            
            if df.empty:
                st.warning("Open Positions Sheet is empty.")
                return

            def clean_num(x):
                try:
                    if pd.isna(x) or str(x).strip() == '':
                        return 0.0
                    return float(str(x).replace(",", "").replace("%", ""))
                except Exception:
                    return 0.0
            
            if 'Total Investment' in df.columns:
                df['_Total_Investment_Num'] = df['Total Investment'].apply(clean_num)
            else:
                df['_Total_Investment_Num'] = 0.0
                
            if 'Current Increase in Value' in df.columns:
                df['_Increase_Num'] = df['Current Increase in Value'].apply(clean_num)
            else:
                df['_Increase_Num'] = 0.0
                
            if 'Current Value' in df.columns:
                df['_Current_Value_Num'] = df['Current Value'].apply(clean_num)
            else:
                df['_Current_Value_Num'] = 0.0
                
            total_closed_profit = 0.0
            if not df_closed.empty and 'Profit' in df_closed.columns:
                df_closed['_Profit_Num'] = df_closed['Profit'].apply(clean_num)
                total_closed_profit = df_closed['_Profit_Num'].sum()
            
            if 'Stock Symbol' not in df.columns:
                st.error("No 'Stock Symbol' column found in sheet.")
                return

            # Calc total investment per stock
            total_inv_sum = df.groupby('Stock Symbol')['_Total_Investment_Num'].sum().rename('Calc_Total_Inv')

            # Pick highest Current Increase in Value per stock
            idx = df.groupby('Stock Symbol')['_Increase_Num'].idxmax()
            best_df = df.loc[idx].copy()
            
            # Join sum back
            best_df = best_df.set_index('Stock Symbol')
            best_df = best_df.join(total_inv_sum, how='left').reset_index()

            global_total_investment = df['_Total_Investment_Num'].sum()
            total_stocks = len(best_df)
            
            # --- Beautiful Metrics Header ---
            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric("Total Open Stocks", f"{total_stocks}")
            with m2:
                st.metric("Global Total Investment", f"₹ {global_total_investment:,.2f}")
            with m3:
                global_current_value = df['_Current_Value_Num'].sum()
                if global_total_investment > 0:
                    overall_increase = ((global_current_value + total_closed_profit - global_total_investment) / global_total_investment) * 100
                else:
                    overall_increase = 0.0
                st.metric("Overall Current Increase (%)", f"{overall_increase:,.2f}%")
                
            st.divider()
            
            # --- NEW: Strategy Summary Selection ---
            all_open_symbols = sorted(best_df['Stock Symbol'].unique().tolist())
            selected_pos = st.selectbox("🔍 View Strategy Signals for Open Position:", ["-- Select a Stock --"] + all_open_symbols, key="pos_summary_select")
            if selected_pos != "-- Select a Stock --":
                render_strategy_summary(selected_pos, rec_data)
            # ---------------------------------------

            def calc_allowed(row):
                mcap = str(row.get('Market Cap', '')).strip().upper()
                if mcap not in ["LC", "MC", "SC"]:
                    mcap = "MC"
                pct = 0.05 if mcap == "LC" else (0.015 if mcap == "SC" else 0.03)
                return (pct * global_total_investment) - row['Calc_Total_Inv']

            best_df['Allowed Investment'] = best_df.apply(calc_allowed, axis=1)

            req_cols = ['Stock Symbol', 'Market Cap', 'Strategy', 'Sector', 'Buy Date', 'Buy Price', 'CMP', 'Qty', 'Current Value', 'Upper Env', 'Max', 'Min']
            available_cols = [c for c in req_cols if c in best_df.columns]
            
            res_df = best_df[available_cols].copy()
            res_df.rename(columns={'Stock Symbol': 'Stockname'}, inplace=True)
            
            res_df.insert(0, 'Allowed Investment', best_df['Allowed Investment'])
            res_df['Current Increase in Value'] = best_df['_Increase_Num']
            res_df['Total Investment'] = best_df['Calc_Total_Inv']
            
            # Ensure numeric columns are floats for proper Streamlit sorting
            cols_to_fmt = ['Allowed Investment', 'Current Increase in Value', 'Total Investment', 'Current Value', 'Buy Price', 'CMP']
            for c in cols_to_fmt:
                if c in res_df.columns:
                    res_df[c] = res_df[c].apply(clean_num)

            def get_threshold(mcap, mult):
                mcap = str(mcap).strip().upper()
                if mcap not in ["LC", "MC", "SC"]: mcap = "MC"
                return (-10.0 * mult) if mcap == "LC" else ((-19.0 * mult) if mcap == "SC" else (-14.0 * mult))

            b_thresh = best_df['Market Cap'].apply(lambda x: get_threshold(x, 1))
            c_thresh = best_df['Market Cap'].apply(lambda x: get_threshold(x, 2))
            d_thresh = best_df['Market Cap'].apply(lambda x: get_threshold(x, 3))
            
            inc = best_df['_Increase_Num']
            
            df_all = res_df.copy()
            df_b = res_df[inc < b_thresh].copy()
            df_c = res_df[inc < c_thresh].copy()
            df_d = res_df[inc < d_thresh].copy()

            # Global column configuration for formatting
            num_cfg = st.column_config.NumberColumn(format="%.2f")
            col_cfg = {c: num_cfg for c in cols_to_fmt}
            
            df_rebuy = pd.DataFrame()
            if not df_closed.empty and 'CMP' in df_closed.columns and 'Buy Price' in df_closed.columns:
                df_closed['_CMP_Num'] = df_closed['CMP'].apply(clean_num)
                df_closed['_Buy_Price_Num'] = df_closed['Buy Price'].apply(clean_num)
                mask_rebuy = (df_closed['_CMP_Num'] > 0) & (df_closed['_Buy_Price_Num'] > 0) & (df_closed['_CMP_Num'] <= df_closed['_Buy_Price_Num'])
                df_rebuy = df_closed[mask_rebuy].copy()
                df_rebuy['CMP'] = df_rebuy['_CMP_Num']
                df_rebuy['Buy Price'] = df_rebuy['_Buy_Price_Num']
                df_rebuy = df_rebuy.drop(columns=['_Profit_Num', '_CMP_Num', '_Buy_Price_Num'], errors='ignore')

            # --- Targets Reached: CMP >= 0.98 * Target ---
            _target_col = next(
                (c for c in ['Target', 'Target Price', 'TP', 'target', 'target_price'] if c in df.columns),
                None
            )
            df_targets = pd.DataFrame()
            _target_col_found = _target_col is not None
            if _target_col_found and 'CMP' in df.columns:
                df['_CMP_Num_t'] = df['CMP'].apply(clean_num)
                df['_Target_Num'] = df[_target_col].apply(clean_num)
                mask_targets = (
                    (df['_CMP_Num_t'] > 0) &
                    (df['_Target_Num'] > 0) &
                    (df['_CMP_Num_t'] >= 0.98 * df['_Target_Num'])
                )
                df_targets_raw = df[mask_targets].copy()
                # Map back to res_df columns using Stock Symbol as key
                if not df_targets_raw.empty:
                    target_syms = df_targets_raw['Stock Symbol'].unique()
                    df_targets = res_df[res_df['Stockname'].isin(target_syms)].copy()
                    # Add Target and % to Target columns for context
                    sym_to_target = df_targets_raw.set_index('Stock Symbol')['_Target_Num'].to_dict()
                    sym_to_cmp = df_targets_raw.set_index('Stock Symbol')['_CMP_Num_t'].to_dict()
                    df_targets['Target'] = df_targets['Stockname'].map(sym_to_target)
                    df_targets['CMP'] = df_targets['Stockname'].map(sym_to_cmp)
                    df_targets['% to Target'] = ((df_targets['CMP'] - df_targets['Target']) / df_targets['Target'] * 100).round(2)
                df.drop(columns=['_CMP_Num_t', '_Target_Num'], errors='ignore', inplace=True)

            # --- Sell Signals: cross-reference open positions with local recommendations ---
            # Strategy definitions: (strategy_label, signal_col, sell_price_col, sell_date_col, envelope_date_trigger)
            _SELL_STRATEGIES = [
                ("Fantastic",  "Fantastic_Signal",  "Fantastic_Sell_Price",   "Fantastic_Sell_Date",   False),
                ("HighLow",    "HighLow_Signal",    "HighLow_Sell_Price",     "HL_High_Found_Date",    False),
                ("Envelope",   "Envelope_Signal",   "Envelope_Sell_Price",    "Envelope_Sell_Date",    True),
                ("Super",      "Super_Signal",      "Super_Target_Price",     "Super_Sell_Date",       False),
                ("BB",         "BB_Signal",         "BB_Upper (SELL)",        "BB_Sell_Date",          False),
                ("SMA",        "SMA_Signal",        "SMA_Sell_Price",         "SMA_Sell_Date",         False),
            ]

            # Load recommendations locally — rec_data is defined after show_open_positions() in script order
            _rec_local = pd.DataFrame()
            _rec_path = os.path.join(os.path.dirname(__file__), "cached_results", "recommendations.csv")
            if os.path.exists(_rec_path):
                try:
                    _rec_local = pd.read_csv(_rec_path)
                except Exception:
                    pass

            sell_rows = []
            if not _rec_local.empty and 'Stock Symbol' in df.columns:
                # Build set of clean open-position ticker symbols
                open_syms = set(df['Stock Symbol'].astype(str).str.strip())

                # Normalise rec Ticker to bare symbol (e.g. NSE:TCS-EQ → TCS)
                rec_clean = _rec_local.copy()
                rec_clean['_sym'] = (
                    rec_clean['Ticker']
                    .astype(str)
                    .str.replace(r'^NSE:', '', regex=True)
                    .str.replace(r'-EQ$', '', regex=True)
                    .str.strip()
                )

                for sym in open_syms:
                    row_mask = rec_clean['_sym'] == sym
                    if not row_mask.any():
                        continue
                    rec_row = rec_clean[row_mask].iloc[0]

                    for strat_label, sig_col, price_col, date_col, env_trigger in _SELL_STRATEGIES:
                        signal_val = str(rec_row.get(sig_col, '')).strip()
                        sell_date  = str(rec_row.get(date_col, '')).strip() if date_col else ''
                        sell_price = str(rec_row.get(price_col, '')).strip() if price_col else ''

                        # Trigger: SELL signal OR (envelope strategy with a populated sell date)
                        is_sell = (signal_val == 'SELL') or (env_trigger and sell_date not in ('', 'nan', 'None', 'NaT'))

                        if is_sell:
                            sell_rows.append({
                                'Stock':      sym,
                                'Strategy':   strat_label,
                                'Sell Price': sell_price if sell_price not in ('', 'nan', 'None') else '-',
                                'Sell Date':  sell_date  if sell_date  not in ('', 'nan', 'None', 'NaT') else '-',
                                'Signal':     signal_val if signal_val else 'SELL (date)',
                            })

            df_sell_signals = pd.DataFrame(sell_rows) if sell_rows else pd.DataFrame(
                columns=['Stock', 'Strategy', 'Sell Price', 'Sell Date', 'Signal']
            )

            # Filter out stale signals: drop rows where Sell Date is > 1 month old
            if not df_sell_signals.empty:
                _cutoff = pd.Timestamp.now() - pd.DateOffset(months=1)
                def _is_recent(sell_date_str):
                    if str(sell_date_str).strip() in ('-', '', 'nan', 'None', 'NaT'):
                        return True  # No date = keep (active signal)
                    try:
                        return pd.to_datetime(sell_date_str) >= _cutoff
                    except Exception:
                        return True
                df_sell_signals = df_sell_signals[df_sell_signals['Sell Date'].apply(_is_recent)].reset_index(drop=True)

            # --- Sleek Tab Layout ---
            t1, t2, t3, t4, t5, t6, t7 = st.tabs([
                "All Open Positions",
                f"B Trades ({len(df_b)})",
                f"C Trades ({len(df_c)})",
                f"D Trades ({len(df_d)})",
                f"Rebuy ({len(df_rebuy)})",
                f"🎯 Targets Reached ({len(df_targets)})",
                f"🚨 Sell Signals ({len(df_sell_signals)})",
            ])
            
            with t1:
                st.dataframe(df_all, hide_index=True, use_container_width=True, height=400, column_config=col_cfg)
            with t2:
                if not df_b.empty: st.dataframe(df_b, hide_index=True, use_container_width=True, height=400, column_config=col_cfg)
                else: st.info("No stocks qualify for B trades category.")
            with t3:
                if not df_c.empty: st.dataframe(df_c, hide_index=True, use_container_width=True, height=400, column_config=col_cfg)
                else: st.info("No stocks qualify for C trades category.")
            with t4:
                if not df_d.empty: st.dataframe(df_d, hide_index=True, use_container_width=True, height=400, column_config=col_cfg)
                else: st.info("No stocks qualify for D trades category.")
            with t5:
                if not df_rebuy.empty: st.dataframe(df_rebuy, hide_index=True, use_container_width=True, height=400, column_config=col_cfg)
                else: st.info("No stocks qualify for Rebuy category.")
            with t6:
                st.caption("Stocks where CMP ≥ 98% of the Target price (from Google Sheets Open Positions).")
                if not _target_col_found:
                    st.warning("⚠️ No 'Target' column found in the Open Positions sheet. Please ensure a column named 'Target', 'Target Price', or 'TP' exists.")
                elif df_targets.empty:
                    st.info("🎯 No stocks have reached their target yet (CMP < 98% of Target for all open positions).")
                else:
                    tgt_col_cfg = {**col_cfg, 'Target': st.column_config.NumberColumn(format="%.2f"), '% to Target': st.column_config.NumberColumn(format="%.2f")}
                    st.dataframe(df_targets, hide_index=True, use_container_width=True, height=400, column_config=tgt_col_cfg)
            with t7:
                st.caption("Open-position stocks that currently have a SELL signal (or Envelope Sell Date) in recommendations.csv.")
                if df_sell_signals.empty:
                    st.info("✅ No SELL signals found for any open position stocks.")
                else:
                    st.dataframe(
                        df_sell_signals.sort_values(['Stock', 'Strategy']),
                        hide_index=True,
                        use_container_width=True,
                        height=min(400, 35 + 35 * len(df_sell_signals)),
                    )


        except Exception as e:
            st.error(f"Failed to fetch or process data: {e}")

if st.sidebar.button("Check current status of stocks"):
    show_open_positions()

# --- Helper: Load Data ---
@st.cache_data(ttl=1800)  # 30-min TTL
def load_master_data():
    return tr.get_all_scrips_data("Sheet3.1 5Apr")

if st.sidebar.button("🔄 Reload Sheet Data", help="Clears cache and re-fetches stock data from Google Sheets"):
    st.cache_data.clear()
    st.rerun()

def load_local_data():
    rec_df = pd.DataFrame()
    hist_df = pd.DataFrame()
    hl_hist_df = pd.DataFrame()
    env_hist_df = pd.DataFrame()
    super_hist_df = pd.DataFrame()
    rsi20_hist_df = pd.DataFrame()
    bb_hist_df = pd.DataFrame()
    kv_hist_df = pd.DataFrame()
    sma_hist_df = pd.DataFrame()
    
    if os.path.exists(REC_FILE):
        try: rec_df = pd.read_csv(REC_FILE)
        except: pass
        
    if os.path.exists(HIST_FILE):
        try: hist_df = pd.read_csv(HIST_FILE)
        except: pass
        
    if os.path.exists(ENV_HIST_FILE):
        try: env_hist_df = pd.read_csv(ENV_HIST_FILE)
        except: pass

    if os.path.exists(HL_HIST_FILE):
        try: hl_hist_df = pd.read_csv(HL_HIST_FILE)
        except: pass

    if os.path.exists(SUPER_HIST_FILE):
        try: super_hist_df = pd.read_csv(SUPER_HIST_FILE)
        except: pass
    if os.path.exists(RSI20_HIST_FILE):
        try: rsi20_hist_df = pd.read_csv(RSI20_HIST_FILE)
        except: pass
    if os.path.exists(BB_HIST_FILE):
        try: bb_hist_df = pd.read_csv(BB_HIST_FILE)
        except: pass
        
    if os.path.exists(KV_HIST_FILE):
        try: kv_hist_df = pd.read_csv(KV_HIST_FILE)
        except: pass
        
    if os.path.exists(SMA_HIST_FILE):
        try: sma_hist_df = pd.read_csv(SMA_HIST_FILE)
        except: pass
        
    return rec_df, hist_df, hl_hist_df, env_hist_df, super_hist_df, rsi20_hist_df, bb_hist_df, kv_hist_df, sma_hist_df

master_df = load_master_data()
rec_data, hist_data, hl_hist_data, env_hist_data, super_hist_data, rsi20_hist_data, bb_hist_data, kv_hist_data, sma_hist_data = load_local_data()

# --- Helper: Prepare Master Data Filters ---
valid_tickers = []
if not master_df.empty:
    if 'scrip' in master_df.columns:
        # Normalize: ensure string and stripped
        master_df['scrip_clean'] = master_df['scrip'].astype(str).str.strip()
        valid_tickers = master_df['scrip_clean'].tolist()

# --- Helper: Apply Filters & Calculate Cols ---
# Calculate Capitalization
if not master_df.empty:
    # Assuming Column B is at index 1.
    # We should verify column name or just verify index.
    # Previous check showed 'S.No.' at index 1.
    col_b_name = master_df.columns[1]
    
    def get_cap_category(val):
        try:
            v = float(val)
            if v < 110: return "LC"
            elif 110 <= v <= 261: return "MC" # Covering the gap 110-111 safely as MC or user intended? "Between 111 and 261". I'll stick to logic: <110 LC, <=261 MC.
            else: return "SC"
        except:
            return "Unknown"

    master_df['Capitalization'] = master_df[col_b_name].apply(get_cap_category)


# --- Past Research View Logic ---
if st.session_state.get('show_research', False):
    st.title("🔬 Past Research Explorer")
    if st.button("⬅️ Back to Dashboard"):
        st.session_state.show_research = False
        st.rerun()

    st.divider()

    # Load Index Weightages for Filter
    WEIGHTAGE_FILE = "index_weightages.csv"
    if os.path.exists(WEIGHTAGE_FILE):
        w_df = pd.read_csv(WEIGHTAGE_FILE)
        available_indices = sorted(w_df['Index'].unique().tolist())
        selected_index = st.selectbox("Select Index", available_indices)
        
        index_stocks = w_df[w_df['Index'] == selected_index]['Symbol'].unique().tolist()
    else:
        st.error("index_weightages.csv not found. Please run fetch_indices_weightage.py first.")
        index_stocks = []

    # Date Range Filter
    r_col1, r_col2 = st.columns(2)
    with r_col1:
        hist_start_date = st.date_input("Start Date", value=pd.to_datetime("2024-01-01").date())
    with r_col2:
        hist_end_date = st.date_input("End Date", value=pd.Timestamp.now().date())

    def filter_history_data(df, stocks, start_d, end_d):
        if df.empty:
            return df
        
        df = df.copy()
        # Clean Tickers
        if 'Ticker' in df.columns:
            df['_clean_t'] = df['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            df = df[df['_clean_t'].isin(stocks)]
        
        # Determine Date Column
        date_cols = ['Buy_Date', 'Buy Date', 'Date of Buy', 'Low Found Date']
        active_date_col = next((c for c in date_cols if c in df.columns), None)
        
        if active_date_col:
            df[active_date_col] = pd.to_datetime(df[active_date_col], errors='coerce').dt.date
            # Filter rows within range (handling NaT automatically via comparison)
            mask = (df[active_date_col] >= start_d) & (df[active_date_col] <= end_d)
            df = df[mask.fillna(False)]
        
        return df.drop(columns=['_clean_t'], errors='ignore')

    st.divider()
    st.subheader(f"Strategy Results for {selected_index}")

    research_tabs = st.tabs([
        "Fantastic", "52Wk HL", "Envelope", "Super", "RSI-20", "Bollinger", "Knoxville", "SMA"
    ])

    with research_tabs[0]:
        f_hist = filter_history_data(hist_data, index_stocks, hist_start_date, hist_end_date)
        st.dataframe(f_hist, use_container_width=True, hide_index=True)

    with research_tabs[1]:
        hl_hist = filter_history_data(hl_hist_data, index_stocks, hist_start_date, hist_end_date)
        st.dataframe(hl_hist, use_container_width=True, hide_index=True)

    with research_tabs[2]:
        env_hist = filter_history_data(env_hist_data, index_stocks, hist_start_date, hist_end_date)
        st.dataframe(env_hist, use_container_width=True, hide_index=True)

    with research_tabs[3]:
        sup_hist = filter_history_data(super_hist_data, index_stocks, hist_start_date, hist_end_date)
        st.dataframe(sup_hist, use_container_width=True, hide_index=True)

    with research_tabs[4]:
        rsi_hist = filter_history_data(rsi20_hist_data, index_stocks, hist_start_date, hist_end_date)
        st.dataframe(rsi_hist, use_container_width=True, hide_index=True)

    with research_tabs[5]:
        bb_hist_filtered = filter_history_data(bb_hist_data, index_stocks, hist_start_date, hist_end_date)
        st.dataframe(bb_hist_filtered, use_container_width=True, hide_index=True)

    with research_tabs[6]:
        kv_hist_filtered = filter_history_data(kv_hist_data, index_stocks, hist_start_date, hist_end_date)
        st.dataframe(kv_hist_filtered, use_container_width=True, hide_index=True)

    with research_tabs[7]:
        sma_hist_filtered = filter_history_data(sma_hist_data, index_stocks, hist_start_date, hist_end_date)
        st.dataframe(sma_hist_filtered, use_container_width=True, hide_index=True)

    st.stop() # Stop rendering the rest of the dashboard

# --- Section: Filters ---
with st.expander("Fundamental Filters", expanded=True):
    st.caption("Apply high-level group filters or specific fundamental metrics from Sheet.")
    
    # Stock Group Selection
    group_col1, group_col2 = st.columns([1, 2])
    with group_col1:
         stock_group = st.radio("Select Stock Group", ["All Stocks", "Super 45", "Good 45", "Recommendations LC", "Recommendations MC", "Recommendations SC"], horizontal=True)
    
    st.divider()
    # Strict single-value boolean columns
    boolean_cols = ["BUY?"]
    
    # Pre-defined multiselect boolean columns
    simple_bools = ["Yearly All-Time High Sales (TTM)", "Yearly All-Time High Net Profit (TTM)"]
    
    filter_cols = [
        "Yearly Sales Growth Score (%)", "Yearly Net Profit Growth Score (%)",
        "Sales 4 Quarter Growth Score (%)", "Net Profit 4 Quarter Growth Score (%)",
        "ROCE %", "ROE %", "Debt / Eq", "Public Hold %", "Net Profit Last Year",
        "Capitalization"
    ] + boolean_cols + simple_bools
    
    # Identify available columns from the list
    available_filters = [c for c in filter_cols if c in master_df.columns]
    
    active_filters = {}
    
    # --- New: Sector & Industry Filters (Multiselect) ---
    st.markdown("#### Categorical Filters")
    cat_col1, cat_col2 = st.columns(2)
    with cat_col1:
        if 'Sector' in master_df.columns:
            all_sectors = sorted(master_df['Sector'].dropna().unique().tolist())
            selected_sectors = st.multiselect("Filter by Sector", options=all_sectors, key="sector_filter")
            if selected_sectors:
                active_filters['Sector'] = ("IN", selected_sectors)
    with cat_col2:
        if 'Industry' in master_df.columns:
            all_industries = sorted(master_df['Industry'].dropna().unique().tolist())
            selected_industries = st.multiselect("Filter by Industry", options=all_industries, key="industry_filter")
            if selected_industries:
                active_filters['Industry'] = ("IN", selected_industries)
                
    st.markdown("#### Numeric & Boolean Filters")
    cols = st.columns(3)
    
    for i, col_name in enumerate([f for f in available_filters if f not in ["Sector", "Industry"]]):
        with cols[i % 3]:
            if st.checkbox(f"Filter {col_name}", key=f"chk_{col_name}"):
                c_op, c_val = st.columns([1, 2])
                with c_op:
                    if col_name in boolean_cols:
                        op = st.selectbox("", ["=="], key=f"op_{col_name}", label_visibility="collapsed", disabled=True)
                    elif col_name == "Capitalization" or col_name in simple_bools:
                        op = st.selectbox("", ["IN"], key=f"op_{col_name}", label_visibility="collapsed", disabled=True)
                    else:
                        op = st.selectbox("", [">=", "<=", "=="], key=f"op_{col_name}", label_visibility="collapsed")
                with c_val:
                    if col_name == "Capitalization":
                         val = st.multiselect("", ["LC", "MC", "SC"], default=["LC", "MC", "SC"], key=f"val_{col_name}", label_visibility="collapsed")
                    elif col_name in simple_bools:
                         val = st.multiselect("", ["TRUE", "FALSE"], default=["TRUE", "FALSE"], key=f"val_{col_name}", label_visibility="collapsed")
                    elif col_name in boolean_cols:
                         val = st.selectbox("", ["TRUE", "FALSE"], key=f"val_{col_name}", label_visibility="collapsed")
                    else:
                         val = st.number_input("", value=0.0, key=f"val_{col_name}", label_visibility="collapsed")
                active_filters[col_name] = (op, val)
    
    # Apply Filters
    filtered_master = master_df.copy()
    
    # Apply General Group Filter
    if stock_group == "Super 45":
        filtered_master = filtered_master[filtered_master['scrip_clean'].isin(SUPER_45)]
    elif stock_group == "Good 45":
        filtered_master = filtered_master[filtered_master['scrip_clean'].isin(GOOD_45)]
    elif stock_group.startswith("Recommendations"):
        cap = stock_group.split()[-1] # "LC", "MC", "SC"
        valid_recs = get_telegram_recommendation_tickers(cap, rec_data, master_df)
        filtered_master = filtered_master[filtered_master['scrip_clean'].isin(valid_recs)]

    if not filtered_master.empty:
        for col, (op, val) in active_filters.items():
            # Conversion logic
            if col not in boolean_cols and col != "Capitalization" and col not in simple_bools and col not in ["Sector", "Industry"]:
                if filtered_master[col].dtype == object:
                     clean_col = filtered_master[col].astype(str).str.replace("%", "").str.replace(",", "")
                     filtered_master[col] = pd.to_numeric(clean_col, errors='coerce')
            
            if op == "IN":
                if col in simple_bools:
                    # Robust matching for stringified boolean flags
                    filtered_master = filtered_master[filtered_master[col].astype(str).str.strip().str.upper().isin([str(v).upper() for v in val])]
                else:
                    filtered_master = filtered_master[filtered_master[col].isin(val)]
            elif op == ">=":
                filtered_master = filtered_master[filtered_master[col] >= val]
            elif op == "<=":
                filtered_master = filtered_master[filtered_master[col] <= val]
            elif op == "==":
                if col in boolean_cols:
                    # Case insensitive string comparison with strip
                    filtered_master = filtered_master[filtered_master[col].astype(str).str.strip().str.upper() == str(val).strip().upper()]
                else:
                    filtered_master = filtered_master[filtered_master[col] == val]
                
        st.write(f"Stocks matching criteria: {len(filtered_master)}")

    # Update valid tickers based on filters
    if 'scrip_clean' in filtered_master.columns:
        valid_tickers = filtered_master['scrip_clean'].tolist()

    # --- Apply Global Signal Type Filter ---
    if selected_signals and not rec_data.empty:
        signal_cols = [c for c in rec_data.columns if c.endswith('_Signal')]
        # Find which tickers in rec_data match any of the selected signals
        # We strip values to ensure robust matching
        match_mask = rec_data[signal_cols].apply(lambda x: x.astype(str).str.strip().isin(selected_signals)).any(axis=1)
        matching_formatted = rec_data.loc[match_mask, 'Ticker'].tolist()
        # Normalize for comparison with valid_tickers
        matching_clean = {t.replace("NSE:", "").replace("-EQ", "").strip() for t in matching_formatted}
        
        # Filter existing valid_tickers (which already respects Group/Fundamental filters)
        valid_tickers = [t for t in valid_tickers if t in matching_clean]
        
        # UI Feedback
        st.write(f"Stocks matching signals: {len(valid_tickers)}")

# --- Section: Global Stock Filter ---
st.divider()

# Prepare list of all stocks from master
all_tickers_for_search = ["All Stocks"]
if not master_df.empty and 'scrip_clean' in master_df.columns:
    all_tickers_for_search += sorted(master_df['scrip_clean'].dropna().unique().tolist())

# Setup Default Index matching session state
current_global = st.session_state.get('global_selected_ticker', None)
default_idx = 0
if current_global in all_tickers_for_search:
    default_idx = all_tickers_for_search.index(current_global)

# Use on_change to set session state
def update_global_search():
    val = st.session_state.global_search_dropdown
    if val == "All Stocks":
        st.session_state.global_selected_ticker = None
    else:
        st.session_state.global_selected_ticker = val

st.selectbox(
    "🔍 Global Stock Filter (Filters all strategy tables)",
    options=all_tickers_for_search,
    index=default_idx,
    key="global_search_dropdown",
    on_change=update_global_search,
    help="Type to search. Filtering will limit all strategies and display stock details."
)

# --- Section: Top Grid (Selected Stock Details) ---
stock_details_placeholder = st.container()
selected_ticker_state = st.session_state.get('global_selected_ticker', None)

if selected_ticker_state:
    st.session_state.dashboard_details_ticker = selected_ticker_state
    
    # Filter strategies to only show this stock (global filter)
    clean_ticker = str(selected_ticker_state).replace("NSE:", "").replace("-EQ", "").strip()
    valid_tickers = [clean_ticker]


# --- Helper: History Popup ---
@st.dialog("Stock History", width="large")
def show_history_dialog(ticker, ticker_hist_df):
    st.caption(f"Historical Performance for {ticker}")
    if not ticker_hist_df.empty:
        cmp_val = None
        if not master_df.empty and 'scrip_clean' in master_df.columns:
             clean_ticker = str(ticker).replace("NSE:", "").replace("-EQ", "").strip()
             row = master_df[master_df['scrip_clean'] == clean_ticker]
             if not row.empty and 'CMP Rs.' in row.columns:
                  try:
                      cmp_val = float(str(row.iloc[0]['CMP Rs.']).replace(",", "").replace("%", ""))
                  except: pass
                  
        if cmp_val is not None:
             def get_hist_pct(r, col_name):
                 try:
                     pval = float(r.get(col_name))
                     if pd.isna(pval): return "NA"
                     pct = ((cmp_val - pval) / cmp_val) * 100
                     return f"{pct:.2f}%"
                 except: return "NA"
                 
             if 'Low Found Price' in ticker_hist_df.columns:
                 ticker_hist_df['Pct_low_From_CMP'] = ticker_hist_df.apply(lambda r: get_hist_pct(r, 'Low Found Price'), axis=1)
             if 'High Found Price' in ticker_hist_df.columns:
                 ticker_hist_df['Pct_high_From_CMP'] = ticker_hist_df.apply(lambda r: get_hist_pct(r, 'High Found Price'), axis=1)

        # Format columns
        display_cols = ['Date of Buy', 'Date of Sell', 'Total Days', '% from 52W High', 'Pct_From_18M_High', 'Pct_From_3Y_High', 'Pct_From_200_DMA', 'Buy Price', 'Sell Price', 
                        'Low Found Date', 'High Found Date', 'Low Found Price', 'High Found Price', 
                        'Pct_low_From_CMP', 'Pct_high_From_CMP',
                        'Buy Date', 'Sell Date', 'Signal Type', 'Gain %', 'Days Held',
                        'Rally_Start_Date', 'Rally_End_Date', 'Rally_Start_Price', 'Rally_High', 'Rally_Pct', 
                        'Buy_Date', 'Buy_Price', 'Target_Price', 'Sell_Date', 'Sell_Price', 'Gain_Pct', 'Days_Held',
                        'Cap_Type', 'RSI_at_Buy', 'Dist_from_High_at_Buy', 'pct_Buy_from_52week_high']
        # Filter cols that exist
        cols = [c for c in display_cols if c in ticker_hist_df.columns]
        st.dataframe(ticker_hist_df[cols], use_container_width=True)
    else:
        st.info("No historical trades recorded.")

# --- Main Section: Recommendations ---
# --- Helper: Strategy Card ---
def draw_strategy_card(title, data, history_df, key_prefix, columns=None, help_text="", date_col=None, sig_col_name=None):
    focus_key = st.session_state.get('focus_strategy')
    if focus_key and focus_key != key_prefix:
        return  # Hide this card if another is focused
        
    data = data.copy()
    if 'Ticker' in data.columns:
        data['_clean_t'] = data['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
        data['Ticker'] = data['_clean_t'] # Clean the ticker for display as requested previously

        # --- Calculate Confidence Score (CS) ---
        if not history_df.empty:
            h_tmp = history_df.copy()
            # Clean tickers in history for matching
            h_tmp['_clean_h'] = h_tmp['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            
            # Identify "Closed" trades based on common sell column names
            sell_cols = ['Sell Date', 'Sell_Date', 'Date of Sell', 'High Found Date']
            active_sell_col = next((c for c in sell_cols if c in h_tmp.columns), None)
            
            # --- Calculate Average CAGR ---
            col_map = {
                'fantastic': ('Date of Buy', 'Date of Sell', 'Buy Price', 'Sell Price'),
                'hl_strategy': ('Low Found Date', 'High Found Date', 'Low Found Price', 'High Found Price'),
                'env_strategy': ('Buy Date', 'Sell Date', 'Buy Price', 'Sell Price'),
                'super_strategy': ('Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price'),
                'rsi20_strategy': ('Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price'),
                'bb_strategy': ('Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price'),
                'knoxville_strategy': ('Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price'),
                'sma_strategy': ('Buy Date', 'Sell Date', 'Buy Price', 'Sell Price')
            }
            
            cols_found = col_map.get(key_prefix)
            if cols_found and all(c in h_tmp.columns for c in cols_found):
                b_date_col, s_date_col, b_price_col, s_price_col = cols_found
                closed = h_tmp[
                    h_tmp[s_price_col].notna() & 
                    h_tmp[b_price_col].notna() & 
                    h_tmp[s_date_col].notna() & 
                    h_tmp[b_date_col].notna()
                ].copy()
                
                if not closed.empty:
                    closed[b_price_col] = pd.to_numeric(closed[b_price_col], errors='coerce')
                    closed[s_price_col] = pd.to_numeric(closed[s_price_col], errors='coerce')
                    closed[b_date_col] = pd.to_datetime(closed[b_date_col], errors='coerce', format='mixed')
                    closed[s_date_col] = pd.to_datetime(closed[s_date_col], errors='coerce', format='mixed')
                    
                    closed['_days'] = (closed[s_date_col] - closed[b_date_col]).dt.days.clip(lower=1)
                    
                    # Filter out invalid prices/dates
                    valid_closed = closed[
                        (closed[b_price_col] > 0) & 
                        (closed[s_price_col] > 0) & 
                        (closed[b_date_col].notna()) & 
                        (closed[s_date_col].notna())
                    ].copy()
                    
                    if not valid_closed.empty:
                        valid_closed['CAGR'] = ((valid_closed[s_price_col] / valid_closed[b_price_col]) ** (365 / valid_closed['_days']) - 1) * 100
                        cagr_avg = valid_closed.groupby('_clean_h')['CAGR'].mean().reset_index(name='Avg CAGR %')
                        data = data.merge(cagr_avg, left_on='_clean_t', right_on='_clean_h', how='left').drop(columns=['_clean_h'])
                    else:
                        data['Avg CAGR %'] = 0.0
                else:
                    data['Avg CAGR %'] = 0.0
            else:
                data['Avg CAGR %'] = 0.0
            
            data['Avg CAGR %'] = data['Avg CAGR %'].fillna(0.0).round(1)
            # ------------------------------

            if active_sell_col:
                # Count records where sell date is not null
                closed_trades = h_tmp[h_tmp[active_sell_col].notna() & (h_tmp[active_sell_col].astype(str).str.strip() != "")]
                cs_counts = closed_trades.groupby('_clean_h').size().reset_index(name='CS')
                data = data.merge(cs_counts, left_on='_clean_t', right_on='_clean_h', how='left').drop(columns=['_clean_h'])
            else:
                data['CS'] = 0
        else:
            data['CS'] = 0
            
        data['CS'] = data['CS'].fillna(0).astype(int)
        # ---------------------------------------

    with st.container(border=True):
        # Display common date if provided
        if date_col and not data.empty and date_col in data.columns:
            common_date = data[date_col].iloc[0]
            if pd.notna(common_date) and str(common_date).strip() not in ("", "None", "nan"):
                st.caption(f"📅 Last Processed: {common_date}")

        col1, col2 = st.columns([10, 2])
        with col1:
            st.subheader(title, help=help_text)

        with col2:
            is_focused = (focus_key == key_prefix)
            if is_focused:
                st.markdown("""
                    <style>
                        .block-container {
                            max-width: 100% !important;
                            padding-left: 2rem !important;
                            padding-right: 2rem !important;
                            padding-top: 1rem !important;
                        }
                    </style>
                """, unsafe_allow_html=True)
            
            hdr_b1, hdr_b2 = st.columns(2)
            with hdr_b1:
                btn_label = "🔽 Un-Focus" if is_focused else "🔍 Focus"
                if st.button(btn_label, key=f"{key_prefix}_focus_btn", help="Isolate this strategy to see more data comfortably", use_container_width=True):
                    st.session_state.focus_strategy = None if is_focused else key_prefix
                    st.rerun()
            with hdr_b2:
                if st.button("📋 Chk Hist", key=f"{key_prefix}_btn_top", help="Check Historical Performance", use_container_width=True):
                    # Resolve selected ticker from selectbox state or table click
                    _sel_t = st.session_state.get(f"{key_prefix}_select")
                    if _sel_t and not history_df.empty:
                        h_tmp = history_df.copy()
                        h_tmp['_clean_t'] = h_tmp['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
                        ticker_hist = h_tmp[h_tmp['_clean_t'] == _sel_t].drop(columns=['_clean_t'])
                        show_history_dialog(_sel_t, ticker_hist)
                    else:
                        st.info("Select a ticker first.")
        
        selected_ticker = None
        
        if not data.empty:
            # Display compact table
            if columns:
                cols_to_show = [c for c in columns if c in data.columns]
            else:
                cols_to_show = ['Ticker', 'Current_Price', 'Last_Processed_Date']
                cols_to_show = [c for c in cols_to_show if c in data.columns]

            if 'CS' in data.columns:
                # Prepend CS and Avg CAGR % to the columns list
                new_cols = []
                if 'Avg CAGR %' in data.columns:
                    new_cols.append('Avg CAGR %')
                new_cols.append('CS')
                cols_to_show = new_cols + [c for c in cols_to_show if c not in new_cols]

            # --- Per-Strategy Filters ---
            with st.expander("🔍 Filter Results", expanded=False):
                f_c1, f_c2, f_c3 = st.columns(3)
                
                # 1. Ticker Filter
                with f_c1:
                    t_q = st.text_input("Ticker Search", key=f"{key_prefix}_filt_t", help="Search by symbol")
                    if t_q:
                        data = data[data['Ticker'].astype(str).str.contains(t_q, case=False)]
                
                # 2. Signal Filter
                with f_c2:
                    if sig_col_name and sig_col_name in data.columns:
                        sig_col = sig_col_name
                    else:
                        # Fallback fragile detection (improved to check columns list)
                        sig_col = next((c for c in data.columns if ('Signal' in c or c == 'Signal Type') and (columns is None or c in columns)), None)
                        if not sig_col:
                            sig_col = next((c for c in data.columns if 'Signal' in c or c == 'Signal Type'), None)

                    if sig_col:
                        # Clean and handle signals robustly
                        # Standardize to uppercase and stripped strings for the dropdown
                        raw_sigs = data[sig_col].dropna().astype(str).str.strip().str.upper().unique().tolist()
                        # Show all unique signals that are not noise
                        sigs = sorted([s for s in raw_sigs if s not in ('', 'NONE', 'NAN', 'HOLD')])
                        
                        sel_sigs = st.multiselect("Signals", sigs, key=f"{key_prefix}_filt_s")
                        if sel_sigs:
                            # Apply filter using the same robust cleaning logic
                            data = data[data[sig_col].astype(str).str.strip().str.upper().isin([s.upper() for s in sel_sigs])]
                
                # 3. Numeric Metric Filters (Multiple)
                with f_c3:
                    def clean_for_filt(x):
                        try: return float(str(x).replace("%", "").replace(",", "").replace("₹", "").strip())
                        except: return 0.0

                    # Identify numeric columns from display list that are worth filtering
                    filter_targets = []
                    common_metrics = ['CS', 'Avg CAGR %']
                    keywords = ['pct', '%', 'gain', 'dist', 'cs', 'cagr']
                    
                    for c in cols_to_show:
                        if c in common_metrics or any(kw in c.lower() for kw in keywords):
                            if c not in filter_targets:
                                filter_targets.append(c)
                    
                    for num_col in filter_targets:
                        if num_col in data.columns:
                            clean_vals = data[num_col].apply(clean_for_filt)
                            if not clean_vals.empty:
                                # Render operation selector and number input
                                st.markdown(f"**{num_col}**")
                                op_col, val_col = st.columns([1, 2])
                                with op_col:
                                    op = st.selectbox("Op", ["==", ">=", "<="], key=f"{key_prefix}_{num_col}_op", index=1, label_visibility="collapsed")
                                with val_col:
                                    # Sensible default: use current min or 0.0
                                    try: 
                                        m_val = float(clean_vals.min())
                                        def_val = m_val if not np.isnan(m_val) else 0.0
                                    except: def_val = 0.0
                                    f_val = st.number_input("Val", value=def_val, key=f"{key_prefix}_{num_col}_val", label_visibility="collapsed")
                                
                                if op == "==":
                                    data = data[clean_vals == f_val]
                                elif op == ">=":
                                    data = data[clean_vals >= f_val]
                                elif op == "<=":
                                    data = data[clean_vals <= f_val]

            # --- Column Configurations for Proper Formatting & Sorting ---
            col_cfg = {}
            for c in cols_to_show:
                # 1. Percentages (detected by column name)
                if any(ext in c.lower() for ext in ['pct', '%', 'gain', 'increase']):
                    # Ensure the data is numeric first
                    def clean_numeric(x):
                        try: return float(str(x).replace("%", "").replace(",", "").replace("₹", "").strip())
                        except: return np.nan
                    
                    data[c] = data[c].apply(clean_numeric)
                    col_cfg[c] = st.column_config.NumberColumn(format="%.2f%%")
                
                # 2. Confidence Score (CS) - Ensure integer
                if c == 'CS':
                    data[c] = pd.to_numeric(data[c], errors='coerce').fillna(0).astype(int)
                    col_cfg[c] = st.column_config.NumberColumn(format="%d")

            df_kwargs = {
                "width": "stretch",
                "use_container_width": True,
                "hide_index": True,
                "on_select": "rerun",
                "selection_mode": "single-row",
                "key": f"{key_prefix}_df",
                "column_config": col_cfg
            }
            if is_focused:
                df_kwargs["height"] = 800
                
            event = st.dataframe(
                data[cols_to_show], 
                **df_kwargs
            )
            
            clicked_ticker = None
            if len(event.selection.rows) > 0:
                row_idx = event.selection.rows[0]
                if row_idx < len(data):
                    clicked_ticker = data.iloc[row_idx]['Ticker']
                    st.session_state.dashboard_details_ticker = clicked_ticker

            # Ticker selectbox (bottom action bar — Chk Hist moved to header)
            tickers_list = data['Ticker'].unique().tolist()
            sel_key = f"{key_prefix}_select"
            
            idx = 0
            
            # Force selectbox state to match clicked table row
            if clicked_ticker and clicked_ticker in tickers_list:
                st.session_state[sel_key] = clicked_ticker
                idx = tickers_list.index(clicked_ticker)
            else:
                # Fall back to global search filter if present
                current_global = st.session_state.get('global_selected_ticker')
                if current_global in tickers_list:
                    # Only default to global if nothing is currently selected in dropdown
                    if sel_key not in st.session_state:
                        st.session_state[sel_key] = current_global
                    idx = tickers_list.index(current_global)
            
            selected_ticker = st.selectbox(
                "Select Ticker for History", 
                options=tickers_list, 
                key=sel_key,
                label_visibility="collapsed"
            )
        else:
            st.info("No recommendations found.")


# --- Strategy Guide ---
with st.expander("Strategy Guide: How it works", expanded=False):
    st.markdown("""
    ### 🚀 Fantastic Strategy
    - **Logic**: Combines Moving Averages (10, 20, 50), Stochastic RSI, and 52-week High distance.
    - **Signals BUY when**: Price < SMA10 < SMA20 < SMA50, Stochastic K/D < 20 (oversold), and price is at least 27% below its 52-week high.
    - **Goal**: Catch oversold bounces in a depressed market for a quick 5% target.

    ### 📉 52 Week High/Low Strategy
    - **Logic**: Uses a rolling **18-month** window for highs and lows.
    - **Signals BUY when**: Price is within 5% of its 18-month LOW.
    - **Signals SELL when**: Price is within 5% of its 18-month HIGH.
    - **Goal**: Long-term mean reversion (buying support and selling resistance).

    ### 🛡️ Envelope Strategy
    - **Logic**: Uses a 13% envelope around the **200-day SMA**. High Line (+13%), Low Line (-13%).
    - **Signals BUY when**: Price touches the Low Line (87% of 200 SMA) or the Mid Line (200 SMA).
    - **Signals SELL when**: Price touches the High Line (113% of 200 SMA).
    - **Goal**: Mean reversion within a defined volatility band.

    ### ⚡ Super Strategy (20% Rally)
    - **Logic**: Detects rallies of consecutive green candles (close > open) with a minimum 20% move.
    - **Trend Validation**: The Rally Start (RS) price must be below the **200-day DMA** on the starting day.
    - **Rally Start (RS)**: Low of the first green candle in the streak.
    - **Rally High (Target)**: High of the last green candle before the first red candle.
    - **Signals BUY when**: Price returns to RS level after the rally ends (`low ≤ RS`).
    - **Signals SELL when**: Price reaches the Rally High target (`high ≥ Rally High`).
    - **Trades from different rallies can coexist simultaneously.**
    - **Goal**: Buy the pullback to the origin of a rally that started while the stock was in a long-term downtrend or consolidation.

    ### 📉 RSI-20 Strategy
    - **Logic**: Targets extreme oversold conditions in stocks that have corrected significantly from their peaks.
    - **Trend Correction**: Price must be down from the **1.5-Year High** by: 
        - Large Cap: 25%+
        - Mid Cap: 30%+
        - Small Cap: 35%+
    - **Momentum**: **RSI (14)** must be below **20**.
    - **Signals BUY when**: Both conditions are met. (Only 1 trade at a time per stock).
    - **Signals SELL when**: Price hits a fixed **5% profit** target.
    - **Goal**: Catch the absolute bottom of a major correction.
 
    ### 🔵 Bollinger Band Strategy
    - **Logic**: Uses a 200-period Bollinger Band (2 standard deviations).
    - **Signals BUY when**: **Close Price** touches or crosses below the Lower Band.
    - **Signals SELL when**: Price reaches or crosses above the Higher Band.
    - **Target**: Higher Band.
    - **Goal**: Swing trade between the volatility extremes of the long-term trend.

    ### 🟢 Knoxville Strategy
    - **Logic**: Port of Rob Booker's Knoxville Divergence. Uses RSI(21), Momentum(20), and 30-period Highs/Lows.
    - **Signals BUY (Bullish KD) when**: Price is at a 30-period Low, RSI < 30, and Momentum was positive somewhere in the lookback window.
    - **Signals SELL (Bearish KD) when**: Price is at a 30-period High, RSI > 70, and Momentum was negative somewhere in the lookback window.
    - **Goal**: Identify trend exhaustion and reversal points.

    ### 📈 SMA Strategy
    - **Logic**: Uses 20, 50, and 200-day Simple Moving Averages.
    - **Signals BUY when**: Price < 20 SMA < 50 SMA < 200 SMA (Catching a deep trend exhaustion).
    - **Signals SELL when**: Price > 20 SMA > 50 SMA > 200 SMA (Catching a trend reversal/over-extension).
    - **Goal**: Trade major trend pullbacks and reversals.

    ### 📢 Telegram Signal Report Rules
    - **Logic**: Generates up to 36 automated reports combining 6 strategies, 3 market capitalizations, and fundamental metrics.
    - **Date Filter**: Only includes signals generated from **Jan 1, 2024** to the current date.
    - **Fundamental Filters**:
        - **Sales TTM**: Must be strictly `TRUE` (Yearly All-Time High Sales).
        - **Net Profit TTM**: Segments reports by `TRUE` and `FALSE` to provide distinct fundamental profiles.
    - **Capitalization & Value Filters**:
        - **Large Cap (LC)**: Must be down at least **19%** from its 52-Week High.
        - **Mid Cap (MC)**: Must be down at least **29%** from its 52-Week High.
        - **Small Cap (SC)**: Must be down at least **36%** from its 52-Week High.
    - **Entry Buffer**: Current Market Price (CMP) must not be more than **5%** above the Buy Price.
    """)

# --- Telegram Integration ---
st.sidebar.divider()
st.sidebar.header("📢 Telegram Notifications")
tg_token = st.sidebar.text_input("Bot Token", value="8735740691:AAG0eIxxj9PHIPr5a80D0lz7rMvgDuNLR1Q", type="password")
tg_chat_id = st.sidebar.text_input("Chat ID", value="5237321801", help="Enter your Telegram Chat ID (get it from @userinfobot)")
if tg_chat_id:
    st.session_state.tg_chat_id = tg_chat_id

if st.sidebar.button("🚀 Send Signal Report to Telegram", use_container_width=True):
    run_telegram_reports(tg_token, tg_chat_id, rec_data, master_df)

# --- Main Layout ---
focus_strategy = st.session_state.get('focus_strategy')

if not focus_strategy:
    row1 = st.columns(3)
    row2 = st.columns(3)
    row3 = st.columns(3)
else:
    row1 = [st.container() for _ in range(3)]
    row2 = [st.container() for _ in range(3)]
    row3 = [st.container() for _ in range(3)]

with row1[0]:
    # Fantastic Indicator Card
    fantastic_df = pd.DataFrame()
    if not rec_data.empty:
        col_name = 'Fantastic_Signal'
        if col_name in rec_data.columns:
            # Filter solely for BUY or SELL signals
            raw_data = rec_data[rec_data[col_name].isin(['BUY', 'SELL'])].copy()
            if not raw_data.empty:
                raw_data['clean_ticker'] = raw_data['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
                if valid_tickers:
                     fantastic_df = raw_data[raw_data['clean_ticker'].isin(valid_tickers)]
                else:
                     fantastic_df = raw_data if master_df.empty else pd.DataFrame()
                
                if not fantastic_df.empty:
                     # CMP Mapping
                     if not master_df.empty and 'scrip_clean' in master_df.columns:
                          cmp_map = dict(zip(master_df['scrip_clean'], pd.to_numeric(master_df['CMP Rs.'], errors='coerce')))
                          fantastic_df['CMP'] = fantastic_df['clean_ticker'].map(cmp_map)
                     else:
                          fantastic_df['CMP'] = None
                     
                     def get_pct_buy_cmp(row):
                          try:
                              cmp_val = float(row.get('CMP', 0))
                              buy_price = float(row.get('Fantastic_Buy_Price', 0))
                              if pd.isna(cmp_val) or pd.isna(buy_price) or buy_price == 0: return "NA"
                              # Calculate % distance: How much % has CMP moved from Buy Price
                              pct = ((cmp_val - buy_price) / buy_price) * 100
                              return f"{pct:.2f}%"
                          except: return "NA"
                     
                     fantastic_df['Pct_Buy_From_CMP'] = fantastic_df.apply(get_pct_buy_cmp, axis=1)
                     fantastic_df['Signal Type'] = fantastic_df['Fantastic_Signal']
                     fantastic_df['Buy Date'] = fantastic_df['Fantastic_Buy_Date'] if 'Fantastic_Buy_Date' in fantastic_df.columns else ""
                     fantastic_df['Sell Date'] = fantastic_df['Fantastic_Sell_Date'] if 'Fantastic_Sell_Date' in fantastic_df.columns else ""
                     
                     # Apply Global Date Filter
    fantastic_df = filter_by_buy_date(fantastic_df, 'Buy Date', selected_dates)
    
    draw_strategy_card("Fantastic Strategy", fantastic_df, hist_data, "fantastic", 
                       columns=['Ticker', 'Pct_From_52W_High', 'Pct_From_3Yr_High', 'Pct_Buy_From_CMP', 'Signal Type', 'Fantastic_Buy_Price', 'Fantastic_Sell_Price', 'Buy Date', 'Sell Date'],
                       help_text="Oversold bounce strategy using MAs, Stochastics, and 52-week high distance.",
                       date_col='Fantastic_Last_Processed_Date',
                       sig_col_name='Signal Type')

with row1[1]:
    # 52 Week High Low Strategy Card
    hl_buy_df = pd.DataFrame()
    if not rec_data.empty:
        col_name = 'HighLow_Signal'
        if col_name in rec_data.columns:
            raw_hl = rec_data[rec_data[col_name].isin(['BUY', 'SELL'])].copy()
            if valid_tickers:
                 raw_hl['clean_ticker'] = raw_hl['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
                 hl_buy_df = raw_hl[raw_hl['clean_ticker'].isin(valid_tickers)]
            else:
                 hl_buy_df = raw_hl if master_df.empty else pd.DataFrame()
                 
            if not hl_buy_df.empty:
                 if not master_df.empty and 'scrip_clean' in master_df.columns:
                      cmp_map = dict(zip(master_df['scrip_clean'], pd.to_numeric(master_df['CMP Rs.'], errors='coerce')))
                      if 'clean_ticker' not in hl_buy_df.columns:
                          hl_buy_df['clean_ticker'] = hl_buy_df['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
                      hl_buy_df['CMP'] = hl_buy_df['clean_ticker'].map(cmp_map)
                 else:
                      hl_buy_df['CMP'] = None
                      
                 def get_pct_from_cmp(row, price_col):
                      try:
                          cmp_val = float(row.get('CMP'))
                          price_val = float(row.get(price_col))
                          if pd.isna(cmp_val) or pd.isna(price_val): return "NA"
                          pct = ((cmp_val - price_val) / cmp_val) * 100
                          return f"{pct:.2f}%"
                      except: return "NA"
                 
                 hl_buy_df['Pct_low_From_CMP'] = hl_buy_df.apply(lambda r: get_pct_from_cmp(r, 'HighLow_Buy_Price'), axis=1)
                 hl_buy_df['Pct_high_From_CMP'] = hl_buy_df.apply(lambda r: get_pct_from_cmp(r, 'HighLow_Sell_Price'), axis=1)
                 
                 def get_signal(row):
                      hp = row.get('HL_High_Found_Price')
                      if pd.notna(hp) and str(hp).strip() not in ['', 'nan', 'None', 'NA']:
                           return "SELL"
                      return "BUY"
                 
                 hl_buy_df['Signal Type'] = hl_buy_df.apply(get_signal, axis=1)
                 hl_buy_df['Buy Date'] = hl_buy_df.get('HL_Low_Found_Date', 'NA')
                 hl_buy_df['Sell Date'] = hl_buy_df.get('HL_High_Found_Date', 'NA')
                 
                 # Apply Global Date Filter
                 hl_buy_df = filter_by_buy_date(hl_buy_df, 'Buy Date', selected_dates)
    
    draw_strategy_card("52 Week High Low", hl_buy_df, hl_hist_data, "hl_strategy",
                       columns=['Ticker', 'Pct_From_52W_High', 'Pct_From_3Yr_High', 'Pct_low_From_CMP', 'Pct_high_From_CMP', 'Signal Type', 'Buy Date', 'HighLow_Buy_Price', 'HighLow_Target_Price', 'Sell Date', 'HighLow_Sell_Price'],
                       help_text="Long-term mean reversion buying 18-month lows and selling 18-month highs.",
                       date_col='HighLow_Last_Processed_Date',
                       sig_col_name='Signal Type')


with row1[2]:
    # Envelope Strategy Card
    env_buy_df = pd.DataFrame()
    if not rec_data.empty:
        col_name = 'Envelope_Signal'
        if col_name in rec_data.columns:
            raw_env = rec_data[rec_data[col_name].astype(str).str.contains("Buy|Sell", case=False, na=False)].copy()
            if valid_tickers:
                 raw_env['clean_ticker'] = raw_env['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
                 env_buy_df = raw_env[raw_env['clean_ticker'].isin(valid_tickers)]
            else:
                 env_buy_df = raw_env if master_df.empty else pd.DataFrame()
            
            if not env_buy_df.empty:
                 env_buy_df['Buy Date'] = env_buy_df['Envelope_Buy_Date'] if 'Envelope_Buy_Date' in env_buy_df.columns else ""
                 env_buy_df['Sell Date'] = env_buy_df['Envelope_Sell_Date'] if 'Envelope_Sell_Date' in env_buy_df.columns else ""
                 env_buy_df['Pct_Buy_From_CMP'] = env_buy_df['Pct_Buy_From_CMP'] if 'Pct_Buy_From_CMP' in env_buy_df.columns else ""
                 
                 # Apply Global Date Filter
                 env_buy_df = filter_by_buy_date(env_buy_df, 'Buy Date', selected_dates)

    draw_strategy_card("Envelope Strategy", env_buy_df, env_hist_data, "env_strategy",
                       columns=['Ticker', 'Pct_From_52W_High', 'Pct_From_3Yr_High', 'Pct_Buy_From_CMP', 'Envelope_Signal', 'Envelope_Buy_Price', 'Envelope_Sell_Price', 'Buy Date', 'Sell Date'],
                       help_text="Mean reversion strategy using a 13% envelope around the 200-day SMA.",
                       date_col='Envelope_Last_Processed_Date',
                       sig_col_name='Envelope_Signal')


with row2[0]:
    # Super Strategy Card
    super_buy_df = pd.DataFrame()
    if not rec_data.empty and 'Super_Signal' in rec_data.columns:
        raw_super = rec_data[rec_data['Super_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_super['clean_ticker'] = raw_super['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            super_buy_df = raw_super[raw_super['clean_ticker'].isin(valid_tickers)]
        else:
            super_buy_df = raw_super if master_df.empty else pd.DataFrame()
        
        # Apply Global Date Filter
        if not super_buy_df.empty:
            super_buy_df['Buy Date'] = super_buy_df['Super_Buy_Date'] if 'Super_Buy_Date' in super_buy_df.columns else ""
            
            # Calculate pct_buy_from_CMP
            if not master_df.empty and 'scrip_clean' in master_df.columns:
                m_tmp = master_df[['scrip_clean', 'CMP Rs.']].copy()
                def clean_cmp_v(x):
                    try: return float(str(x).replace(",", "").replace("%", ""))
                    except: return 0.0
                m_tmp['_CMP_Internal'] = m_tmp['CMP Rs.'].apply(clean_cmp_v)
                super_buy_df = super_buy_df.merge(m_tmp[['scrip_clean', '_CMP_Internal']], left_on='clean_ticker', right_on='scrip_clean', how='left')
                
                def calc_super_dist_pct(row):
                    try:
                        bp = float(row.get('Super_RS_Price', 0))
                        cmp = float(row.get('_CMP_Internal', 0))
                        if bp > 0:
                            return round(((cmp - bp) / bp) * 100, 2)
                    except: pass
                    return np.nan
                super_buy_df['pct_buy_from_CMP'] = super_buy_df.apply(calc_super_dist_pct, axis=1)
            else:
                super_buy_df['pct_buy_from_CMP'] = np.nan

            super_buy_df = filter_by_buy_date(super_buy_df, 'Buy Date', selected_dates)

    draw_strategy_card(
        "⚡ Super Strategy (20% Rally)",
        super_buy_df,
        super_hist_data,
        "super_strategy",
        columns=[
            'Ticker', 'Super_Signal', 'Super_RS_Price', 'pct_buy_from_CMP', 'Super_Target_Price',
            'Super_Rally_Start_Date', 'Buy Date',
            'Super_Possible_Gain_Pct', 'Super_Pct_from_52W_High', 'Super_Pct_from_3Yr_High'
        ],
        help_text="Buys when price returns to the start of a 20%+ consecutive green candle rally. Target = Rally High.",
        date_col='Super_Last_Processed_Date',
        sig_col_name='Super_Signal'
    )

with row3[1]:
    # RSI-20 Strategy Card
    rsi_buy_df = pd.DataFrame()
    if not rec_data.empty and 'RSI20_Signal' in rec_data.columns:
        raw_rsi = rec_data[rec_data['RSI20_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_rsi['clean_ticker'] = raw_rsi['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            rsi_buy_df = raw_rsi[raw_rsi['clean_ticker'].isin(valid_tickers)]
        else:
            rsi_buy_df = raw_rsi if master_df.empty else pd.DataFrame()
        
        # Apply Global Date Filter
        if not rsi_buy_df.empty:
            rsi_buy_df['Buy Date'] = rsi_buy_df['RSI20_Buy_Date'] if 'RSI20_Buy_Date' in rsi_buy_df.columns else ""
            rsi_buy_df = filter_by_buy_date(rsi_buy_df, 'Buy Date', selected_dates)

    draw_strategy_card(
        "📉 RSI-20 Strategy",
        rsi_buy_df,
        rsi20_hist_data,
        "rsi20_strategy",
        columns=[
            'Ticker', 'RSI20_Signal', 'RSI20_Buy_Price', 'RSI20_Target',
            'RSI20_RSI', 'RSI20_Dist_High', 'RSI20_Cap_Type', 'Buy Date'
        ],
        help_text="Buys extreme deep-correction stocks (25-35% drop) when RSI(14) falls below 20. Target = 5% gain.",
        date_col='RSI20_Last_Processed_Date',
        sig_col_name='RSI20_Signal'
    )

with row2[2]:
    # Bollinger Band Strategy Card
    bb_buy_df = pd.DataFrame()
    if not rec_data.empty and 'BB_Signal' in rec_data.columns:
        raw_bb = rec_data[rec_data['BB_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_bb['clean_ticker'] = raw_bb['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            bb_buy_df = raw_bb[raw_bb['clean_ticker'].isin(valid_tickers)]
        else:
            bb_buy_df = raw_bb if master_df.empty else pd.DataFrame()
            
        # Apply Global Date Filter
        if not bb_buy_df.empty:
            bb_buy_df['Buy Date'] = bb_buy_df['BB_Buy_Date'] if 'BB_Buy_Date' in bb_buy_df.columns else ""
            bb_buy_df = filter_by_buy_date(bb_buy_df, 'Buy Date', selected_dates)

    draw_strategy_card(
        "🔵 Bollinger Band Strategy",
        bb_buy_df,
        bb_hist_data,
        "bb_strategy",
        columns=[
            'Ticker', 'BB_Pct_from_52W_High', 'BB_Pct_from_3Yr_High', 'BB_Signal', 'BB_Lower (BUY)', 'BB_Upper (SELL)',
            'BB_Buy_Date', 'BB_Sell_Date', 'BB_Pct_Buy_From_CMP'
        ],
        help_text="Buys at the 200-period Lower Bollinger Band and sells at the Higher Band.",
        date_col='BB_Last_Processed_Date',
        sig_col_name='BB_Signal'
    )

with row3[0]:
    # Knoxville Strategy Card
    kv_buy_df = pd.DataFrame()
    if not rec_data.empty and 'KV_Signal' in rec_data.columns:
        raw_kv = rec_data[rec_data['KV_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_kv['clean_ticker'] = raw_kv['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            kv_buy_df = raw_kv[raw_kv['clean_ticker'].isin(valid_tickers)]
        else:
            kv_buy_df = raw_kv if master_df.empty else pd.DataFrame()
            
        # Apply Global Date Filter
        if not kv_buy_df.empty:
            kv_buy_df['Buy Date'] = kv_buy_df['KV_Buy_Date'] if 'KV_Buy_Date' in kv_buy_df.columns else ""
            kv_buy_df = filter_by_buy_date(kv_buy_df, 'Buy Date', selected_dates)

    draw_strategy_card(
        "🟢 Knoxville Strategy",
        kv_buy_df,
        kv_hist_data,
        "knoxville_strategy",
        columns=[
            'Ticker', 'KV_Signal', 'KV_RSI', 'KV_Mom',
            'Buy Date'
        ],
        help_text="Rob Booker's Knoxville Divergence: Bullish KD for BUY, Bearish KD for SELL.",
        date_col='KV_Last_Processed_Date',
        sig_col_name='KV_Signal'
    )

with row2[1]:
    # SMA Strategy Card
    sma_buy_df = pd.DataFrame()
    if not rec_data.empty and 'SMA_Signal' in rec_data.columns:
        raw_sma = rec_data[rec_data['SMA_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_sma['clean_ticker'] = raw_sma['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            sma_buy_df = raw_sma[raw_sma['clean_ticker'].isin(valid_tickers)]
        else:
            sma_buy_df = raw_sma if master_df.empty else pd.DataFrame()
            
        # Apply Global Date Filter
        if not sma_buy_df.empty:
            sma_buy_df['Buy Date'] = sma_buy_df['SMA_Buy_Date'] if 'SMA_Buy_Date' in sma_buy_df.columns else ""
            sma_buy_df = filter_by_buy_date(sma_buy_df, 'Buy Date', selected_dates)

    draw_strategy_card(
        "📈 SMA Strategy",
        sma_buy_df,
        sma_hist_data,
        "sma_strategy",
        columns=[
            'Ticker', 'SMA_Signal', 'SMA_Buy_Price', 'SMA_Sell_Price',
            'Buy Date', 'SMA_Sell_Date', 'SMA_Pct_Buy_From_CMP', 'SMA_Pct_from_52W_High', 'SMA_Pct_from_3Yr_High'
        ],
        help_text="Uses 20, 50, and 200 SMA for trend exhaustion and reversal signals.",
        date_col='SMA_Last_Processed_Date',
        sig_col_name='SMA_Signal'
    )

# --- Render Stock Details using dynamic state ---
details_ticker = st.session_state.get('dashboard_details_ticker')
if details_ticker:
    with stock_details_placeholder:
        clean_dt = str(details_ticker).replace("NSE:", "").replace("-EQ", "").strip()
        
        row = pd.DataFrame()
        if not master_df.empty and 'scrip_clean' in master_df.columns:
            row = master_df[master_df['scrip_clean'] == clean_dt]
        
        if not row.empty:
            max_col = len(row.columns)
            indices = list(range(3, min(27, max_col))) 
            if 49 < max_col:
                indices.append(49)
                
            display_df = row.iloc[:, indices]
            with st.container(border=True):
                st.markdown(f"### {clean_dt} Details")
                tv_link = f"https://in.tradingview.com/chart/?symbol=NSE%3A{clean_dt}"
                scr_link = f"https://www.screener.in/company/{clean_dt}/consolidated/"
                st.markdown(f"[📈 TradingView]({tv_link}) | [📊 Screener.in]({scr_link})")
                
                # --- Reusing helper for Strategy Signals Summary ---
                render_strategy_summary(details_ticker, rec_data)
                # --------------------------------------------------

                metrics = display_df.columns.tolist()
                cols = st.columns(4)
                val_row = display_df.iloc[0]
                
                for i, metric in enumerate(metrics):
                    val = val_row[metric]
                    disp_val = str(val)
                    try:
                         clean_val = str(val).replace(",", "").replace("%", "")
                         if clean_val.replace(".", "", 1).isdigit():
                             f_val = float(clean_val)
                             disp_val = f"{f_val:,.2f}"
                    except: pass
                    cols[i % 4].metric(label=metric, value=disp_val)
        else:
            st.info(f"No details found in Sheet for {clean_dt}")

# --- Stock History Explorer (Legacy/Global) ---
st.divider()
with st.expander("Full Market Explorer"):
    all_tickers = rec_data['Ticker'].unique().tolist() if not rec_data.empty else []
    if all_tickers:
        selected = st.selectbox("Select any Ticker", options=all_tickers)
        if selected and not hist_data.empty:
            t_hist = hist_data[hist_data['Ticker'] == selected]
            st.dataframe(t_hist)
    else:
        st.write("No data available.")

