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
SATTAR_67_HIST_FILE  = os.path.join(CACHE_DIR, "sattar_67_history.csv")
SNR_MAJOR_HIST_FILE  = os.path.join(CACHE_DIR, "snr_major_history.csv")
SNR_SWING_HIST_FILE  = os.path.join(CACHE_DIR, "snr_swing_history.csv")
SNR_SHORT_HIST_FILE  = os.path.join(CACHE_DIR, "snr_short_history.csv")
BE_HIST_FILE = os.path.join(CACHE_DIR, "bullish_engulfing_history.csv")
BR_HIST_FILE = os.path.join(CACHE_DIR, "bearish_engulfing_history.csv")
DB_HIST_FILE = os.path.join(CACHE_DIR, "doji_buy_history.csv")
DS_HIST_FILE = os.path.join(CACHE_DIR, "doji_short_history.csv")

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

@st.cache_data(ttl=1800)
def load_master_data():
    return tr.get_all_scrips_data("Sheet3.1 5Apr")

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
    sattar_67_hist_df = pd.DataFrame()
    snr_major_hist_df = pd.DataFrame()
    snr_swing_hist_df = pd.DataFrame()
    snr_short_hist_df = pd.DataFrame()
    be_hist_df = pd.DataFrame()
    br_hist_df = pd.DataFrame()
    db_hist_df = pd.DataFrame()
    ds_hist_df = pd.DataFrame()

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
    if os.path.exists(SATTAR_67_HIST_FILE):
        try: sattar_67_hist_df = pd.read_csv(SATTAR_67_HIST_FILE)
        except: pass
    if os.path.exists(SNR_MAJOR_HIST_FILE):
        try: snr_major_hist_df = pd.read_csv(SNR_MAJOR_HIST_FILE)
        except: pass
    if os.path.exists(SNR_SWING_HIST_FILE):
        try: snr_swing_hist_df = pd.read_csv(SNR_SWING_HIST_FILE)
        except: pass
    if os.path.exists(SNR_SHORT_HIST_FILE):
        try: snr_short_hist_df = pd.read_csv(SNR_SHORT_HIST_FILE)
        except: pass
    if os.path.exists(BE_HIST_FILE):
        try: be_hist_df = pd.read_csv(BE_HIST_FILE)
        except: pass
    if os.path.exists(BR_HIST_FILE):
        try: br_hist_df = pd.read_csv(BR_HIST_FILE)
        except: pass
    if os.path.exists(DB_HIST_FILE):
        try: db_hist_df = pd.read_csv(DB_HIST_FILE)
        except: pass
    if os.path.exists(DS_HIST_FILE):
        try: ds_hist_df = pd.read_csv(DS_HIST_FILE)
        except: pass
    return rec_df, hist_df, hl_hist_df, env_hist_df, super_hist_df, rsi20_hist_df, bb_hist_df, kv_hist_df, sma_hist_df, sattar_67_hist_df, snr_major_hist_df, snr_swing_hist_df, snr_short_hist_df, be_hist_df, br_hist_df, db_hist_df, ds_hist_df

# Load data at startup
master_df = load_master_data()
rec_data, hist_data, hl_hist_data, env_hist_data, super_hist_data, rsi20_hist_data, bb_hist_data, kv_hist_data, sma_hist_data, sattar_67_hist_data, snr_major_hist_data, snr_swing_hist_data, snr_short_hist_data, be_hist_data, br_hist_data, db_hist_data, ds_hist_data = load_local_data()

# Calculate Capitalization and CS Score right after load so they're available
# to every downstream code path (including Refresh All's telegram report call)
# in this script run, not just handlers positioned later in the file.
if not master_df.empty:
    # Assuming Column B is at index 1.
    col_b_name = master_df.columns[1]

    def get_cap_category(val):
        try:
            v = float(val)
            if v < 110: return "LC"
            elif 110 <= v <= 261: return "MC"
            else: return "SC"
        except:
            return "Unknown"

    # Store the raw numeric score in CS column
    master_df['CS'] = pd.to_numeric(master_df[col_b_name], errors='coerce')
    # Store the category in Capitalization column
    master_df['Capitalization'] = master_df[col_b_name].apply(get_cap_category)

# --- Prepare valid_tickers list (MUST be done early so strategy cards can use it) ---
valid_tickers = []
if not master_df.empty:
    if 'scrip' in master_df.columns:
        # Normalize: ensure string and stripped
        master_df['scrip_clean'] = master_df['scrip'].astype(str).str.strip()
        valid_tickers = master_df['scrip_clean'].tolist()
    elif 'scrip_clean' not in master_df.columns:
        master_df['scrip_clean'] = ""

# Add NSE indices to valid_tickers so they appear in UI
try:
    indices = tr.get_nse_indices()
    indices_clean = [idx.replace('NSE:', '').replace('-EQ', '').strip() for idx in indices]
    valid_tickers.extend(indices_clean)
    print(f"✅ Loaded {len(indices_clean)} NSE indices into valid_tickers. Total: {len(valid_tickers)}")
except Exception as e:
    print(f"⚠️ Error loading indices for UI: {e}")

# --- Sidebar ---
st.sidebar.header("Controls")
force_scan = st.sidebar.checkbox("Force Scan (Full Update)", value=False, help="If checked, skips daily optimization and re-calculates signals from the earliest cached data for each stock.")

if st.sidebar.button("🔄 Reload Sheet Data", help="Clears cache and re-fetches stock data from Google Sheets"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.divider()
st.sidebar.header("📢 Telegram Config")
tg_token = st.sidebar.text_input("Bot Token", value="8735740691:AAG0eIxxj9PHIPr5a80D0lz7rMvgDuNLR1Q", type="password")
tg_chat_id = st.sidebar.text_input("Chat ID", value="5237321801", help="Enter your Telegram Chat ID (get it from @userinfobot)")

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

# strict_mode is rendered inside the Fundamental Filters expander (below), but initialised
# here via session_state so it is available to sidebar buttons that execute earlier in the script.
if 'strict_mode' not in st.session_state:
    st.session_state['strict_mode'] = False
strict_mode = st.session_state.get('strict_mode', False)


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

def apply_strict_3yr_filter(df, cap_col='Capitalization', pct_col='Pct_From_3Yr_High'):
    """Filter rows where Pct_From_3Yr_High meets per-cap strict thresholds.
    LC  <= -20 | MC <= -35 | SC / unknown <= -45
    Missing/empty values are treated as -60 (always pass).
    """
    STRICT_THRESH = {"LC": -20.0, "MC": -35.0, "SC": -45.0}
    DEFAULT_THRESH = -45.0   # for empty/unknown cap
    MISSING_VALUE  = -60.0   # assumed value when pct column is blank

    def _pct(val):
        try:
            v = float(str(val).replace("%", "").replace(",", "").strip())
            return v
        except:
            return MISSING_VALUE  # treat missing as -60 (always passes)

    def _thresh(cap):
        c = str(cap).strip().upper() if cap else ""
        return STRICT_THRESH.get(c, DEFAULT_THRESH)

    if pct_col not in df.columns:
        return df  # column absent → can't filter, pass all through

    df = df.copy()
    df['_strict_pct']    = pd.to_numeric(df[pct_col].apply(_pct), errors='coerce').fillna(MISSING_VALUE).astype(float)
    df['_strict_thresh'] = (df[cap_col].apply(_thresh) if cap_col in df.columns else DEFAULT_THRESH)
    df['_strict_thresh'] = pd.to_numeric(df['_strict_thresh'], errors='coerce').fillna(DEFAULT_THRESH).astype(float)
    df = df[df['_strict_pct'] <= df['_strict_thresh']]
    df = df.drop(columns=['_strict_pct', '_strict_thresh'])
    return df


def get_telegram_recommendation_tickers(target_cap, rec_data, master_df, strict=False):
    start_date = pd.to_datetime("2024-01-01").date()
    end_date = pd.Timestamp.now().date()
    date_range = (start_date, end_date)

    strategies = [
        {"name": "Fantastic Strategy", "key": "fantastic", "signal_col": "Fantastic_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_Buy_From_CMP", "date_col": "Fantastic_Buy_Date"},
        {"name": "52 Week High Low", "key": "hl_strategy", "signal_col": "HighLow_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_low_From_CMP", "date_col": "HL_Low_Found_Date"},
        {"name": "Envelope Strategy", "key": "env_strategy", "signal_col": "Envelope_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_Buy_From_CMP", "date_col": "Envelope_Buy_Date"},
        {"name": "Super Strategy", "key": "super_strategy", "signal_col": "Super_Signal", "pct_52w": "Super_Pct_from_52W_High", "pct_cmp": "pct_buy_from_CMP", "date_col": "Super_Buy_Date"},
        {"name": "Bollinger Band", "key": "bb_strategy", "signal_col": "BB_Signal", "pct_52w": "BB_Pct_from_52W_High", "pct_cmp": "BB_Pct_Buy_From_CMP", "date_col": "BB_Buy_Date"},
        {"name": "SMA Strategy", "key": "sma_strategy", "signal_col": "SMA_Signal", "pct_52w": "SMA_Pct_from_52W_High", "pct_cmp": "SMA_Pct_Buy_From_CMP", "date_col": "SMA_Buy_Date"},
        {"name": "Knoxville Strategy", "key": "knoxville_strategy", "signal_col": "KV_Signal", "pct_52w": "KV_Pct_from_52W_High", "pct_cmp": "KV_Pct_Buy_From_CMP", "date_col": "KV_Buy_Date"},
        {"name": "67 Ka Funda", "key": "sattar_67_strategy", "signal_col": "S67_Signal", "pct_52w": "S67_Curr_Pct_From_3Yr_High", "pct_cmp": "S67_Pct_From_Entry_CMP", "date_col": "S67_Entry_Date"},
        {"name": "SnR Major",  "key": "snr_major_strategy", "signal_col": "SnR_Maj_Signal", "pct_52w": "SnR_Maj_Pct_From_Resistance", "pct_cmp": "SnR_Maj_Pct_From_Support", "date_col": "SnR_Maj_Run_Date"},
        {"name": "SnR Swing",  "key": "snr_swing_strategy", "signal_col": "SnR_Swg_Signal", "pct_52w": "SnR_Swg_Pct_From_Resistance", "pct_cmp": "SnR_Swg_Pct_From_Support", "date_col": "SnR_Swg_Run_Date"},
        {"name": "SnR Short",  "key": "snr_short_strategy", "signal_col": "SnR_Sht_Signal", "pct_52w": "SnR_Sht_Pct_From_Resistance", "pct_cmp": "SnR_Sht_Pct_From_Support", "date_col": "SnR_Sht_Run_Date"},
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

        # Strict 3Yr High filter (applied per-row using the row's own Capitalization)
        if strict and 'Pct_From_3Yr_High' in df_strat.columns:
            df_strat = apply_strict_3yr_filter(df_strat, cap_col='Capitalization', pct_col='Pct_From_3Yr_High')

        if not df_strat.empty:
            # Add passing tickers
            passed_tickers.update(df_strat['_clean_t'].tolist())

    return list(passed_tickers)

def expand_snr_all_signals(df, prefix):
    """Explode SnR *_All_Signals string into one row per channel.
    Sets CS = that channel's score so the CS column shows scores like 41.
    Format per token: SIGNAL:Support→Resistance(sc:Score)
    """
    all_sig_col = f'{prefix}_All_Signals'
    if df.empty or all_sig_col not in df.columns:
        return df

    rows = []
    for _, orig_row in df.iterrows():
        signals_str = str(orig_row.get(all_sig_col, ''))
        parts = [p.strip() for p in signals_str.split('|') if p.strip() and signals_str not in ('nan', 'None', '')]
        if not parts:
            rows.append(orig_row.to_dict())
            continue

        cmp_val = 0.0
        try: cmp_val = float(orig_row.get(f'{prefix}_CMP', 0) or 0)
        except: pass

        for part in parts:
            try:
                sig_type, rest   = part.split(':', 1)
                sup_res_part, sc = rest.split('(sc:', 1)
                score = int(sc.rstrip(')'))
                sup   = float(sup_res_part.split('→')[0])
                res   = float(sup_res_part.split('→')[1])

                new_row = orig_row.to_dict()
                new_row[f'{prefix}_Signal']           = sig_type.strip()
                new_row[f'{prefix}_Support']          = sup
                new_row[f'{prefix}_Resistance']       = res
                new_row[f'{prefix}_Score']            = score
                new_row[f'{prefix}_Channel_Gain_Pct'] = round((res / sup - 1) * 100, 2) if sup > 0 else None
                new_row['CS'] = score
                if cmp_val > 0:
                    new_row[f'{prefix}_Pct_From_Support']    = round((cmp_val / sup - 1) * 100, 2)
                    new_row[f'{prefix}_Pct_From_Resistance'] = round((cmp_val / res - 1) * 100, 2)
                rows.append(new_row)
            except Exception:
                continue

    return pd.DataFrame(rows).reset_index(drop=True) if rows else df

def run_telegram_reports(token, chat_id, rec_data, master_df, strict=False):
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
        {"name": "SMA Strategy", "key": "sma_strategy", "signal_col": "SMA_Signal", "pct_52w": "SMA_Pct_from_52W_High", "pct_cmp": "SMA_Pct_Buy_From_CMP", "date_col": "SMA_Buy_Date", "cols": ['Ticker', 'CS', 'SMA_Signal', 'SMA_Pct_Buy_From_CMP', 'SMA_Pct_from_52W_High', 'SMA_Buy_Date']},
        {"name": "Knoxville Strategy", "key": "knoxville_strategy", "signal_col": "KV_Signal", "pct_52w": "KV_Pct_from_52W_High", "pct_cmp": "KV_Pct_Buy_From_CMP", "date_col": "KV_Buy_Date", "cols": ['Ticker', 'CS', 'KV_Signal', 'KV_RSI', 'KV_Mom', 'KV_Pct_Buy_From_CMP', 'KV_Pct_from_52W_High', 'KV_Buy_Date', 'KV_Sell_Date']},
        {"name": "67 Ka Funda", "key": "sattar_67_strategy", "signal_col": "S67_Signal", "pct_52w": "S67_Curr_Pct_From_3Yr_High", "pct_cmp": "S67_Pct_From_Entry_CMP", "date_col": "S67_Entry_Date", "cols": ['Ticker', 'S67_Signal', 'S67_Entry_Price', 'S67_Target_Price', 'S67_Pct_Down_At_Entry', 'S67_Pct_From_Entry_CMP', 'S67_Entry_Date', 'S67_Curr_Pct_From_3Yr_High']},
        {"name": "SnR Major", "key": "snr_major_strategy", "signal_col": "SnR_Maj_Signal", "pct_52w": "SnR_Maj_Pct_From_Resistance", "pct_cmp": "SnR_Maj_Pct_From_Support", "date_col": "SnR_Maj_Run_Date", "diff_extra_key": "SnR_Maj_Resistance", "cols": ['Ticker', 'SnR_Maj_Signal', 'Pct_From_52W_High', 'Pct_From_3Yr_High', 'SnR_Maj_Support', 'SnR_Maj_Resistance', 'SnR_Maj_Pct_From_Support', 'SnR_Maj_Pct_From_Resistance', 'SnR_Maj_Channel_Gain_Pct', 'SnR_Maj_Score', 'SnR_Maj_CMP']},
        {"name": "SnR Swing",  "key": "snr_swing_strategy", "signal_col": "SnR_Swg_Signal", "pct_52w": "SnR_Swg_Pct_From_Resistance", "pct_cmp": "SnR_Swg_Pct_From_Support", "date_col": "SnR_Swg_Run_Date", "diff_extra_key": "SnR_Swg_Resistance", "cols": ['Ticker', 'SnR_Swg_Signal', 'Pct_From_52W_High', 'Pct_From_3Yr_High', 'SnR_Swg_Support', 'SnR_Swg_Resistance', 'SnR_Swg_Pct_From_Support', 'SnR_Swg_Pct_From_Resistance', 'SnR_Swg_Channel_Gain_Pct', 'SnR_Swg_Score', 'SnR_Swg_CMP']},
        {"name": "SnR Short",  "key": "snr_short_strategy", "signal_col": "SnR_Sht_Signal", "pct_52w": "SnR_Sht_Pct_From_Resistance", "pct_cmp": "SnR_Sht_Pct_From_Support", "date_col": "SnR_Sht_Run_Date", "diff_extra_key": "SnR_Sht_Resistance", "cols": ['Ticker', 'SnR_Sht_Signal', 'Pct_From_52W_High', 'Pct_From_3Yr_High', 'SnR_Sht_Support', 'SnR_Sht_Resistance', 'SnR_Sht_Pct_From_Support', 'SnR_Sht_Pct_From_Resistance', 'SnR_Sht_Channel_Gain_Pct', 'SnR_Sht_Score', 'SnR_Sht_CMP']},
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

    # Drop any CS that came from master_df merge (it's a different field, not our confidence score)
    if 'CS' in rec_full.columns:
        rec_full = rec_full.drop(columns=['CS'])

    # --- Pre-compute CS per strategy from history files ---
    # CS = closed trade count (rows with non-null sell date) per ticker per strategy
    _hist_cs_config = {
        'fantastic':          (HIST_FILE,           'Date of Sell'),
        'hl_strategy':        (HL_HIST_FILE,         'High Found Date'),
        'env_strategy':       (ENV_HIST_FILE,        'Sell Date'),
        'super_strategy':     (SUPER_HIST_FILE,      'Sell_Date'),
        'bb_strategy':        (BB_HIST_FILE,         'Sell_Date'),
        'sma_strategy':       (SMA_HIST_FILE,        'Sell Date'),
        'knoxville_strategy': (KV_HIST_FILE,         'Sell_Date'),
        'sattar_67_strategy': (SATTAR_67_HIST_FILE,  'Exit_Date'),
        'snr_major_strategy': (SNR_MAJOR_HIST_FILE,  None),  # CS = S/R zone count
        'snr_swing_strategy': (SNR_SWING_HIST_FILE,  None),
        'snr_short_strategy': (SNR_SHORT_HIST_FILE,  None),
        'be_strategy':        (BE_HIST_FILE,         'Sell_Date'),
        'br_strategy':        (BR_HIST_FILE,         'Sell_Date'),
    }
    hist_cs_map = {}
    for _k, (_hf, _sc) in _hist_cs_config.items():
        _cs = {}
        try:
            if os.path.exists(_hf):
                _hdf = pd.read_csv(_hf)
                if 'Ticker' in _hdf.columns:
                    _hdf['_c'] = _hdf['Ticker'].astype(str).str.replace("NSE:", "", regex=False).str.replace("-EQ", "", regex=False).str.strip()
                    if _sc and _sc in _hdf.columns:
                        _closed = _hdf[_hdf[_sc].notna() & (_hdf[_sc].astype(str).str.strip() != "")]
                        _cs = _closed.groupby('_c').size().to_dict()
                    else:
                        _cs = _hdf.groupby('_c').size().to_dict()
        except: pass
        hist_cs_map[_k] = _cs
    # -------------------------------------------------------

    caps = ["LC", "MC", "SC", "NC"]  # Added NC for Not Classified
    cap_thresholds = {"LC": -19, "MC": -29, "SC": -36, "NC": -19}  # NC uses SC threshold

    # Snapshot of last-sent signals per report, so this run can be split into
    # New / Existing / Removed sections instead of a flat table each time.
    signal_snapshot = notifier.load_signal_snapshot()
    today_str = pd.Timestamp.now().strftime('%Y-%m-%d')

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
                # Capitalization - Fill missing values with "NC" (Not Classified)
                if 'Capitalization' in df_strat.columns:
                    df_strat['Capitalization'] = df_strat['Capitalization'].fillna('NC').astype(str).str.strip().str.upper()
                else:
                    df_strat['Capitalization'] = 'NC'
                
                df_strat = df_strat[df_strat['Capitalization'] == cap]
                
                # Sales TTM = TRUE
                if "Yearly All-Time High Sales (TTM)" in df_strat.columns:
                    df_strat = df_strat[df_strat["Yearly All-Time High Sales (TTM)"].astype(str).str.strip().str.upper() == "TRUE"]
                
                # Profit TTM = prof_val
                if "Yearly All-Time High Net Profit (TTM)" in df_strat.columns:
                    df_strat = df_strat[df_strat["Yearly All-Time High Net Profit (TTM)"].astype(str).str.strip().str.upper() == prof_val]
                
                if df_strat.empty: continue

                # --- Expand SnR all_signals into one row per channel ---
                # Must happen before pct filters so filter works per channel
                if strat['key'] == 'snr_major_strategy':
                    df_strat = expand_snr_all_signals(df_strat, 'SnR_Maj')
                elif strat['key'] == 'snr_swing_strategy':
                    df_strat = expand_snr_all_signals(df_strat, 'SnR_Swg')
                elif strat['key'] == 'snr_short_strategy':
                    df_strat = expand_snr_all_signals(df_strat, 'SnR_Sht')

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

                # Strict 3Yr High filter
                if strict and 'Pct_From_3Yr_High' in df_strat.columns:
                    df_strat = apply_strict_3yr_filter(df_strat, cap_col='Capitalization', pct_col='Pct_From_3Yr_High')

                # --- Fix CS: use history-based confidence score, not master_df column ---
                if strat['key'] not in ('snr_major_strategy', 'snr_swing_strategy'):
                    cs_ticker_map = hist_cs_map.get(strat['key'], {})
                    clean_col = '_clean_t' if '_clean_t' in df_strat.columns else None
                    if clean_col:
                        df_strat['CS'] = df_strat[clean_col].map(cs_ticker_map).fillna(0).astype(int)
                    else:
                        df_strat['CS'] = 0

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

                # --- Diff against the last-sent snapshot for this exact report ---
                report_key = f"{strat['key']}_{cap}_{prof_label}"
                extra_key_col = strat.get('diff_extra_key')
                current_records = notifier.build_signal_records(df_strat, cols_to_show, extra_key_col=extra_key_col)
                previous_records = signal_snapshot.get(report_key, {}).get('signals', {})

                new_rows, existing_rows, deleted_rows = notifier.diff_signal_records(current_records, previous_records)
                new_df = pd.DataFrame(new_rows, columns=cols_to_show) if new_rows else pd.DataFrame(columns=cols_to_show)
                existing_df = pd.DataFrame(existing_rows, columns=cols_to_show) if existing_rows else pd.DataFrame(columns=cols_to_show)
                deleted_df = pd.DataFrame(deleted_rows, columns=cols_to_show) if deleted_rows else pd.DataFrame(columns=cols_to_show)

                if notifier.send_telegram_diff_report(token, chat_id, report_title, new_df, existing_df, deleted_df, cols_to_show):
                    report_count += 1
                    time.sleep(0.5) # Rate limit safety

                # Stage this report's snapshot for the next run (written once, after the loop)
                signal_snapshot[report_key] = {'signals': current_records, 'last_sent_date': today_str}

    notifier.save_signal_snapshot(signal_snapshot)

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

if st.sidebar.button("📊 Sync Indices Data", use_container_width=True, help="Syncs historical data for all 120 NSE indices from 2021-01-01."):
    with st.spinner("Syncing Indices Data..."):
        try:
            indices = tr.get_nse_indices()
            if not indices:
                st.sidebar.warning("⚠️ No indices found in angel_master.csv")
            else:
                st.sidebar.info(f"Syncing {len(indices)} NSE indices...")
                success_count = 0
                failed_count = 0
                failed_indices = []  # Track failed indices
                
                for idx in indices:
                    try:
                        result = tr.sync_stock_data(idx, interval=1440, verbose=False)
                        if result is not None and len(result) > 0:
                            success_count += 1
                        else:
                            failed_count += 1
                            failed_indices.append(idx)
                            print(f"⚠️ SYNC FAILED: {idx} - No data returned")
                    except Exception as e:
                        failed_count += 1
                        failed_indices.append(idx)
                        print(f"❌ SYNC ERROR: {idx} - Exception: {e}")
                
                # Summary log
                print(f"\n{'='*60}")
                print(f"📊 SYNC SUMMARY")
                print(f"{'='*60}")
                print(f"✅ Success: {success_count}/{len(indices)}")
                print(f"❌ Failed: {failed_count}/{len(indices)}")
                if failed_indices:
                    print(f"\n❌ Failed Indices List:")
                    for fail_idx in failed_indices:
                        print(f"   - {fail_idx}")
                print(f"{'='*60}\n")
                
                st.sidebar.success(f"✅ Indices Sync Complete! Success: {success_count}, Failed: {failed_count}")
                if failed_indices:
                    st.sidebar.warning(f"⚠️ {failed_count} indices failed. Check terminal logs for details.")
                time.sleep(1.5)
                st.rerun()
        except Exception as e:
            st.sidebar.error(f"❌ Indices Sync Error: {e}")

if st.sidebar.button("🧹 Clear Today's Candles", use_container_width=True, help="Removes today's row (if present) from every cached CSV, in case it was fetched intraday/incomplete."):
    with st.spinner("Clearing today's candles..."):
        cache_dir = "cache"
        if not os.path.exists(cache_dir):
            st.sidebar.error("❌ Cache directory not found.")
        else:
            today_str = pd.Timestamp.now().strftime("%Y-%m-%d")
            files = [f for f in os.listdir(cache_dir) if f.endswith(".csv")]
            cleared_count = 0
            for fname in files:
                fpath = os.path.join(cache_dir, fname)
                try:
                    df = pd.read_csv(fpath)
                    if "timestamp" in df.columns and (df["timestamp"] == today_str).any():
                        df = df[df["timestamp"] != today_str]
                        df.to_csv(fpath, index=False)
                        cleared_count += 1
                except Exception as e:
                    print(f"⚠️ Failed to clear today's candle from {fname}: {e}")
            st.sidebar.success(f"✅ Cleared today's ({today_str}) candle from {cleared_count} file(s).")
            time.sleep(1.5)
            st.rerun()

if st.sidebar.button("Update Prices (FULL Mode)", use_container_width=True, help="Updates the latest day's prices using Angel One FULL mode API."):
    with st.spinner("Updating FULL Mode Prices..."):
        cache_dir = "cache"
        if not os.path.exists(cache_dir):
            st.sidebar.error("❌ Cache directory not found.")
        else:
            files = [f for f in os.listdir(cache_dir) if f.endswith("_1440.csv")]
            scrips = [f.replace("_1440.csv", "") for f in files]
            if not scrips:
                st.sidebar.warning("⚠️ No cached stocks found.")
            else:
                try:
                    tr.update_prices_full_mode_cache(scrips)
                    st.sidebar.success(f"✅ FULL Mode Update Complete for {len(scrips)} stocks! Check logs for details.")
                    time.sleep(1.5)
                    st.rerun()
                except Exception as e:
                    st.sidebar.error(f"❌ Update Error: {e}")

# ── Cache Verification helper (shared by both verify buttons) ─────────────────
def _run_cache_verify(files_to_check: list, cache_dir: str):
    """
    Verifies a list of cache files against Angel One historical API.
    Returns (mismatches, errors, checked_count).
    Each mismatch: {"ticker": str, "rows": [{"date", "field", "cache", "api", "diff"}]}
    """
    import helper_angel

    mismatches = []
    errors     = []
    checked    = 0

    try:
        if not hasattr(helper_angel, 'hist_obj') or helper_angel.hist_obj is None:
            helper_angel.login_historical()
    except Exception as login_err:
        st.error(f"❌ Could not login to Angel One: {login_err}")
        return mismatches, errors, checked

    progress    = st.progress(0)
    status_text = st.empty()
    total       = len(files_to_check)

    for idx, fname in enumerate(files_to_check):
        ticker     = fname.replace("_1440.csv", "")
        cache_file = os.path.join(cache_dir, fname)
        status_text.text(f"Checking {ticker} ({idx+1}/{total})...")

        try:
            # ── Read cache ────────────────────────────────────────────────────
            df_cache = pd.read_csv(cache_file)
            date_col = (
                'timestamp' if 'timestamp' in df_cache.columns
                else 'date'  if 'date'      in df_cache.columns
                else None
            )
            if date_col is None or df_cache.empty:
                errors.append(f"{ticker}: empty or unreadable cache")
                continue

            df_cache[date_col] = pd.to_datetime(df_cache[date_col], errors='coerce')
            df_cache = df_cache.dropna(subset=[date_col]).sort_values(date_col)

            if df_cache.empty:
                errors.append(f"{ticker}: no rows to verify")
                continue

            # ── Resolve token ─────────────────────────────────────────────────
            tok = helper_angel.get_tokens(ticker)
            if not tok:
                errors.append(f"{ticker}: token not found")
                continue

            # ── Fetch from API in 1500-day chunks (API limit = 2000 days) ─────
            exch        = ticker[:3]
            CHUNK_DAYS  = 1500
            start_dt    = df_cache[date_col].iloc[0]
            end_dt      = df_cache[date_col].iloc[-1]
            all_api_rows = []
            chunk_start  = start_dt

            while chunk_start <= end_dt:
                chunk_end  = min(chunk_start + pd.Timedelta(days=CHUNK_DAYS), end_dt)
                resp = helper_angel.hist_obj.getCandleData(historicDataParams={
                    "exchange":    exch,
                    "symboltoken": str(tok),
                    "interval":    "ONE_DAY",
                    "fromdate":    chunk_start.strftime("%Y-%m-%d 09:00"),
                    "todate":      chunk_end.strftime("%Y-%m-%d 16:00"),
                })
                time.sleep(0.4)  # respect 3 req/sec limit
                if resp and resp.get("data"):
                    all_api_rows.extend(resp["data"])
                chunk_start = chunk_end + pd.Timedelta(days=1)

            if not all_api_rows:
                errors.append(f"{ticker}: API returned no data for full range")
                continue

            df_api = pd.DataFrame(all_api_rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
            df_api["timestamp"] = pd.to_datetime(df_api["timestamp"]).dt.tz_localize(None).dt.normalize()
            df_api = df_api.drop_duplicates(subset="timestamp").set_index("timestamp")

            # ── Compare every cache row against API ───────────────────────────
            cache_indexed = df_cache.set_index(date_col)
            cache_indexed.index = cache_indexed.index.normalize()
            cache_indexed = cache_indexed[~cache_indexed.index.duplicated(keep='last')]

            stock_mismatches = []
            for ts, cache_row in cache_indexed.iterrows():
                if ts not in df_api.index:
                    continue  # weekend / holiday gap — skip
                api_row = df_api.loc[ts]

                for col in ["open", "high", "low", "close"]:
                    if col not in cache_row or col not in api_row:
                        continue
                    try:
                        cache_val = round(float(cache_row[col]), 2)
                        api_val   = round(float(api_row[col]),   2)
                    except (ValueError, TypeError):
                        continue
                    # Tolerance: 0.5 points or 0.5%, whichever is larger
                    if abs(cache_val - api_val) > max(0.5, abs(api_val) * 0.005):
                        stock_mismatches.append({
                            "date":  ts.strftime("%Y-%m-%d"),
                            "field": col,
                            "cache": cache_val,
                            "api":   api_val,
                            "diff":  round(cache_val - api_val, 2),
                        })

            if stock_mismatches:
                mismatches.append({"ticker": ticker, "rows": stock_mismatches})

            checked += 1

        except Exception as e:
            errors.append(f"{ticker}: {e}")

        progress.progress((idx + 1) / total)

    progress.empty()
    status_text.empty()
    return mismatches, errors, checked


def _show_verify_results(mismatches, errors, checked):
    if mismatches:
        st.error(f"⚠️ Data mismatch found in **{len(mismatches)}** of {checked} stocks checked!")
        for m in mismatches:
            lines = [
                f"  • {r['date']} | {r['field'].upper()}: cache={r['cache']} | api={r['api']} | diff={r['diff']}"
                for r in m["rows"]
            ]
            st.error(f"**{m['ticker']}**\n" + "\n".join(lines))
    else:
        st.success(f"✅ Successfully verified **{checked}** stocks — cache data matches Angel One API.")

    if errors:
        with st.expander(f"⚠️ {len(errors)} stock(s) could not be verified"):
            for e in errors:
                st.text(f"• {e}")


# ── Verify Cache (30 random stocks) ──────────────────────────────────────────
if st.sidebar.button("🔍 Verify Cache", use_container_width=True, help="Randomly picks 30 stocks and cross-checks cache data against the Angel One API."):
    import random
    cache_dir = "cache"
    files = [f for f in os.listdir(cache_dir) if f.endswith("_1440.csv")]
    if not files:
        st.error("❌ No cache files found.")
    else:
        sample = random.sample(files, min(30, len(files)))
        with st.spinner(f"Verifying {len(sample)} stocks against Angel One API..."):
            mismatches, errors, checked = _run_cache_verify(sample, cache_dir)
        _show_verify_results(mismatches, errors, checked)

# ── Verify Cache (All stocks) ─────────────────────────────────────────────────
if st.sidebar.button("🔍 Verify Cache (All)", use_container_width=True, help="Checks ALL cached stocks against Angel One API. Takes ~15–20 min for 2000 stocks."):
    cache_dir = "cache"
    files = [f for f in os.listdir(cache_dir) if f.endswith("_1440.csv")]
    if not files:
        st.error("❌ No cache files found.")
    else:
        with st.spinner(f"Verifying all {len(files)} stocks against Angel One API..."):
            mismatches, errors, checked = _run_cache_verify(files, cache_dir)
        _show_verify_results(mismatches, errors, checked)

if st.sidebar.button("Refresh All Strategies"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found. Please add gspread-creds.json and gspread2.json to the project folder.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found in Google Sheet.")
    else:
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         total = len(formatted_tickers)
         
         # Track failures
         failed_tickers = []
         strategy_failures = {
             'Fantastic': [], 'HighLow': [], 'Envelope': [],
             'Super': [], 'BB': [], 'SMA': [], 'Knoxville': [],
             '67KaFunda': [], 'SnRMajor': [], 'SnRSwing': [], 'SnRShort': [], 'BullishEngulfing': [], 'BearishEngulfing': []
         }
         
         from datetime import datetime as _dt
         
         print(f"\n{'='*60}")
         print(f"🚀 STARTING STRATEGY REFRESH FOR {total} TICKERS (excl. RSI-20)")
         print(f"⏰ Started at: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         print(f"{'='*60}\n")
         
         # --- Step 1: Fantastic Strategy ---
         st.sidebar.info("1/12 🔄 Fantastic Strategy...")
         print(f"▶️  [1/12] Fantastic Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Fantastic: {ticker} ({i+1}/{total})")
             try:
                 tr.Fantastic_Indicator(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 strategy_failures['Fantastic'].append(ticker)
                 failed_tickers.append(ticker)
                 print(f"❌ Fantastic failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [1/12] Fantastic Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         
         # --- Step 2: 52Wk High/Low Strategy ---
         st.sidebar.info("2/12 🔄 52Wk High/Low Strategy...")
         print(f"▶️  [2/12] HighLow Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"HighLow: {ticker} ({i+1}/{total})")
             try:
                 tr.HighLow_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 strategy_failures['HighLow'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ HighLow failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [2/12] HighLow Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         
         # --- Step 3: Envelope Strategy ---
         st.sidebar.info("3/12 🔄 Envelope Strategy...")
         print(f"▶️  [3/12] Envelope Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Envelope: {ticker} ({i+1}/{total})")
             try:
                 tr.Envelope_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 strategy_failures['Envelope'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ Envelope failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [3/12] Envelope Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         
         # --- Step 4: Super Strategy (Parallel - same as individual button) ---
         st.sidebar.info("4/12 🔄 Super Strategy (Parallel)...")
         print(f"▶️  [4/12] Super Strategy (Parallel) - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         tr.clear_super_strategy_cache()
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         
         def update_progress_super(current, total_t):
             prog_bar.progress(current / total_t)
             status_txt.text(f"Super Scan: {current}/{total_t} tickers")
         
         try:
             tr.run_parallel_super(formatted_tickers, workers=8, force_refresh=force_scan, progress_callback=update_progress_super)
             print(f"✅  [4/12] Super Strategy (Parallel) - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         except Exception as e:
             strategy_failures['Super'].append("PARALLEL_FAILED")
             print(f"❌  [4/12] Super Strategy parallel failed: {e}")
         prog_bar.empty()
         status_txt.empty()
         
         # --- Step 5: Bollinger Band Strategy ---
         st.sidebar.info("5/12 🔄 Bollinger Band Strategy...")
         print(f"▶️  [5/12] Bollinger Band Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"BB: {ticker} ({i+1}/{total})")
             try:
                 tr.BB_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 strategy_failures['BB'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ BB failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [5/12] Bollinger Band Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         
         # --- Step 6: SMA Strategy ---
         st.sidebar.info("6/12 🔄 SMA Strategy...")
         print(f"▶️  [6/12] SMA Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"SMA: {ticker} ({i+1}/{total})")
             try:
                 tr.SMA_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 strategy_failures['SMA'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ SMA failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [6/12] SMA Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")

         # --- Step 7: Knoxville Strategy ---
         st.sidebar.info("7/12 🔄 Knoxville Strategy...")
         print(f"▶️  [7/12] Knoxville Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Knoxville: {ticker} ({i+1}/{total})")
             try:
                 tr.Knoxville_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 strategy_failures['Knoxville'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ Knoxville failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [7/12] Knoxville Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")

         # --- Step 8: 67 Ka Funda Strategy ---
         st.sidebar.info("8/12 🔄 67 Ka Funda Strategy...")
         print(f"▶️  [8/12] 67 Ka Funda Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"67 Ka Funda: {ticker} ({i+1}/{total})")
             try:
                 tr.Sattar_67_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 strategy_failures['67KaFunda'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ 67 Ka Funda failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [8/12] 67 Ka Funda Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")

         # --- Step 9: SnR Major Strategy (always force-refreshed) ---
         st.sidebar.info("9/12 🔄 SnR Major Strategy...")
         print(f"▶️  [9/12] SnR Major Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"SnR Major: {ticker} ({i+1}/{total})")
             try:
                 tr.SnR_Major_Strategy(ticker, verbose=False, force_refresh=True)
             except Exception as e:
                 strategy_failures['SnRMajor'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ SnR Major failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [9/12] SnR Major Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")

         # --- Step 10: SnR Swing Strategy (always force-refreshed) ---
         st.sidebar.info("10/12 🔄 SnR Swing Strategy...")
         print(f"▶️  [10/12] SnR Swing Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"SnR Swing: {ticker} ({i+1}/{total})")
             try:
                 tr.SnR_Swing_Strategy(ticker, verbose=False, force_refresh=True)
             except Exception as e:
                 strategy_failures['SnRSwing'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ SnR Swing failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [10/12] SnR Swing Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")

         # --- Step 11: SnR Short Strategy (always force-refreshed) ---
         st.sidebar.info("11/12 🔄 SnR Short Strategy...")
         print(f"▶️  [11/12] SnR Short Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"SnR Short: {ticker} ({i+1}/{total})")
             try:
                 tr.SnR_Short_Strategy(ticker, verbose=False, force_refresh=True)
             except Exception as e:
                 strategy_failures['SnRShort'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ SnR Short failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [11/12] SnR Short Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")

         # --- Step 12: Bullish Engulfing Strategy ---
         st.sidebar.info("12/13 🔄 Bullish Engulfing Strategy...")
         print(f"▶️  [12/13] Bullish Engulfing Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Bullish Engulfing: {ticker} ({i+1}/{total})")
             try:
                 tr.BullishEngulfing_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 strategy_failures['BullishEngulfing'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ Bullish Engulfing failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [12/13] Bullish Engulfing Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")

         # --- Step 13: Bearish Engulfing Strategy ---
         st.sidebar.info("13/13 🔄 Bearish Engulfing Strategy...")
         print(f"▶️  [13/13] Bearish Engulfing Strategy - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Bearish Engulfing: {ticker} ({i+1}/{total})")
             try:
                 tr.BearishEngulfing_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 strategy_failures['BearishEngulfing'].append(ticker)
                 if ticker not in failed_tickers:
                     failed_tickers.append(ticker)
                 print(f"❌ Bearish Engulfing failed for {ticker}: {e}")
             prog_bar.progress((i+1)/total)
         prog_bar.empty()
         status_txt.empty()
         print(f"✅  [13/13] Bearish Engulfing Strategy - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")

         # --- Summary ---
         print(f"\n{'='*60}")
         print(f"📊 STRATEGY REFRESH SUMMARY")
         print(f"{'='*60}")
         print(f"✅ Successfully processed: {total - len(failed_tickers)}/{total} tickers")
         print(f"❌ Failed tickers: {len(failed_tickers)}/{total}")
         
         if failed_tickers:
             print(f"\n❌ Tickers with failures:")
             for ticker in failed_tickers[:10]:
                 print(f"   - {ticker}")
             if len(failed_tickers) > 10:
                 print(f"      ... and {len(failed_tickers)-10} more")
         
         print(f"\n📋 Strategy-wise failures:")
         for strategy, fails in strategy_failures.items():
             if fails:
                 print(f"   {strategy}: {len(fails)} failures")
                 for ticker in fails[:5]:
                     print(f"      - {ticker}")
                 if len(fails) > 5:
                     print(f"      ... and {len(fails)-5} more")
         print(f"{'='*60}\n")
         
         if failed_tickers:
             st.sidebar.warning(f"⚠️ {len(failed_tickers)} tickers had failures. Check terminal logs.")
         else:
             st.sidebar.success("✅ All 11 Strategies Updated Successfully!")

         # --- Step 12: Send Telegram Reports ---
         print(f"▶️  [12/12] Telegram Reports - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         st.sidebar.info("📨 Sending Telegram Reports...")
         updated_rec_data = pd.read_csv(REC_FILE) if os.path.exists(REC_FILE) else rec_data
         run_telegram_reports(tg_token, tg_chat_id, updated_rec_data, master_df, strict=strict_mode)
         st.sidebar.success("✅ Telegram Reports Sent!")
         print(f"✅  [12/12] Telegram Reports - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         
         print(f"\n{'='*60}")
         print(f"🏁 ALL DONE at: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
         print(f"{'='*60}\n")
         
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
            from datetime import datetime as _dt
            formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
            total    = len(formatted_tickers)
            ok_count = 0
            failed   = []
            progress = st.progress(0)
            status   = st.empty()
            print(f"\n{'='*60}\n🔵 Fantastic — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
            for i, ticker in enumerate(formatted_tickers):
                status.text(f"Fantastic: {ticker} ({i+1}/{total})")
                try:
                    tr.Fantastic_Indicator(ticker, verbose=False, force_refresh=force_scan)
                    ok_count += 1
                except Exception as e:
                    failed.append(ticker)
                    print(f"  ❌ {ticker}: {e}")
                progress.progress((i+1)/total)
            status.empty(); progress.empty()
            print(f"{'='*60}\n✅ Fantastic COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
            if failed: [print(f"      • {t}") for t in failed]
            print(f"{'='*60}\n")
            if failed: st.warning(f"⚠️ Fantastic: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
            else:       st.success(f"✅ Fantastic Scan Complete — {ok_count}/{total} stocks processed.")
            time.sleep(1); st.rerun()

if st.sidebar.button("Refresh 52Wk High/Low"):
    with st.spinner("Scanning Market (52Wk HL)..."):
        scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
        if scrips is None:
            st.sidebar.error("❌ Google Sheet credentials not found. Please add gspread-creds.json and gspread2.json to the project folder.")
        elif not scrips:
            st.sidebar.warning("⚠️ No tickers found in Google Sheet.")
        else:
            from datetime import datetime as _dt
            formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
            total    = len(formatted_tickers)
            ok_count = 0
            failed   = []
            progress = st.progress(0)
            status   = st.empty()
            print(f"\n{'='*60}\n🔵 52Wk High/Low — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
            for i, ticker in enumerate(formatted_tickers):
                status.text(f"52Wk HL: {ticker} ({i+1}/{total})")
                try:
                    tr.HighLow_Strategy(ticker, verbose=False, force_refresh=force_scan)
                    ok_count += 1
                except Exception as e:
                    failed.append(ticker)
                    print(f"  ❌ {ticker}: {e}")
                progress.progress((i+1)/total)
            status.empty(); progress.empty()
            print(f"{'='*60}\n✅ 52Wk High/Low COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
            if failed: [print(f"      • {t}") for t in failed]
            print(f"{'='*60}\n")
            if failed: st.warning(f"⚠️ 52Wk HL: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
            else:       st.success(f"✅ High/Low Scan Complete — {ok_count}/{total} stocks processed.")
            time.sleep(1); st.rerun()

if st.sidebar.button("Refresh Envelope Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found. Please add gspread-creds.json and gspread2.json to the project folder.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found in Google Sheet.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        total    = len(formatted_tickers)
        ok_count = 0
        failed   = []
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        print(f"\n{'='*60}\n🔵 Envelope — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"Envelope: {ticker} ({i+1}/{total})")
            try:
                tr.Envelope_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ Envelope COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ Envelope: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
        else:       st.success(f"✅ Envelope Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("Refresh Super Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found. Please add gspread-creds.json and gspread2.json to the project folder.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        tr.clear_super_strategy_cache()
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        total      = len(formatted_tickers)
        print(f"\n{'='*60}\n🔵 Super Strategy — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")

        ok_count = 0
        failed   = []

        def _super_progress_cb(current, total):
            prog_bar.progress(current / total)
            status_txt.text(f"Super Scan: {current}/{total} tickers")

        try:
            # run_parallel_super doesn't expose per-ticker errors easily,
            # so we wrap the whole call and report at the batch level.
            tr.run_parallel_super(formatted_tickers, workers=8, force_refresh=force_scan, progress_callback=_super_progress_cb)
            ok_count = total
            print(f"{'='*60}\n✅ Super Strategy COMPLETE: {ok_count}/{total} ok  (parallel)\n{'='*60}\n")
            st.success(f"✅ Super Strategy Scan Complete — {ok_count}/{total} stocks processed.")

            # --- Send Telegram Reports ---
            print(f"▶️  Super Strategy: Telegram Reports - START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
            st.sidebar.info("📨 Sending Telegram Reports...")
            updated_rec_data = pd.read_csv(REC_FILE) if os.path.exists(REC_FILE) else rec_data
            run_telegram_reports(tg_token, tg_chat_id, updated_rec_data, master_df, strict=strict_mode)
            st.sidebar.success("✅ Telegram Reports Sent!")
            print(f"✅  Super Strategy: Telegram Reports - COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
        except Exception as e:
            print(f"{'='*60}\n❌ Super Strategy FAILED: {e}\n{'='*60}\n")
            st.sidebar.error(f"Error during parallel scan: {e}")
        time.sleep(1); st.rerun()

if st.sidebar.button("Refresh RSI-20 Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        tr.clear_super_strategy_cache()
        total    = len(formatted_tickers)
        ok_count = 0
        failed   = []
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        print(f"\n{'='*60}\n🔵 RSI-20 — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"RSI-20: {ticker} ({i+1}/{total})")
            try:
                tr.RSI20_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ RSI-20 COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ RSI-20: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
        else:       st.success(f"✅ RSI-20 Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("Refresh Bullish Engulfing Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        total    = len(formatted_tickers)
        ok_count = 0
        failed   = []
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        print(f"\n{'='*60}\n🟡 Bullish Engulfing — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"Bullish Engulfing: {ticker} ({i+1}/{total})")
            try:
                tr.BullishEngulfing_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ Bullish Engulfing COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ Bullish Engulfing: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
        else:       st.success(f"✅ Bullish Engulfing Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("Refresh Bearish Engulfing Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        total    = len(formatted_tickers)
        ok_count = 0
        failed   = []
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        print(f"\n{'='*60}\n🔴 Bearish Engulfing — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"Bearish Engulfing: {ticker} ({i+1}/{total})")
            try:
                tr.BearishEngulfing_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ Bearish Engulfing COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ Bearish Engulfing: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
        else:       st.success(f"✅ Bearish Engulfing Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("Refresh Doji Buy Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        total    = len(formatted_tickers)
        ok_count = 0
        failed   = []
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        print(f"\n{'='*60}\n🟢 Doji Buy — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"Doji Buy: {ticker} ({i+1}/{total})")
            try:
                tr.DojiBuy_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ Doji Buy COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ Doji Buy: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
        else:       st.success(f"✅ Doji Buy Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("Refresh Doji Short Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        total    = len(formatted_tickers)
        ok_count = 0
        failed   = []
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        print(f"\n{'='*60}\n🟠 Doji Short — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"Doji Short: {ticker} ({i+1}/{total})")
            try:
                tr.DojiShort_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ Doji Short COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ Doji Short: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
        else:       st.success(f"✅ Doji Short Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("Refresh Bollinger Band Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        total    = len(formatted_tickers)
        ok_count = 0
        failed   = []
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        print(f"\n{'='*60}\n🔵 Bollinger Band — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"BB: {ticker} ({i+1}/{total})")
            try:
                tr.BB_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ Bollinger Band COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ Bollinger Band: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
        else:       st.success(f"✅ Bollinger Band Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("Refresh Knoxville Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        total    = len(formatted_tickers)
        ok_count = 0
        failed   = []
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        print(f"\n{'='*60}\n🔵 Knoxville — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"Knoxville: {ticker} ({i+1}/{total})")
            try:
                tr.Knoxville_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ Knoxville COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ Knoxville: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
        else:       st.success(f"✅ Knoxville Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("Refresh SMA Strategy"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        total    = len(formatted_tickers)
        ok_count = 0
        failed   = []
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        print(f"\n{'='*60}\n🔵 SMA Strategy — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"SMA: {ticker} ({i+1}/{total})")
            try:
                tr.SMA_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ SMA Strategy COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ SMA: {ok_count}/{total} ok, {len(failed)} failed. Check terminal.")
        else:       st.success(f"✅ SMA Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("🔴 Refresh 67 Ka Funda", use_container_width=True):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        total      = len(formatted_tickers)
        ok_count   = 0
        failed     = []

        print(f"\n{'='*60}")
        print(f"🔴 67 Ka Funda — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Total tickers: {total}")
        print(f"{'='*60}")

        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"67 Ka Funda: {ticker} ({i+1}/{total})")
            try:
                tr.Sattar_67_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker)
                print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)

        prog_bar.empty()
        status_txt.empty()

        # ── Console summary ───────────────────────────────────────────────────
        print(f"\n{'='*60}")
        print(f"🔴 67 Ka Funda — COMPLETE: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   ✅ Success : {ok_count}/{total}")
        print(f"   ❌ Failed  : {len(failed)}/{total}")
        if failed:
            print(f"   Failed tickers:")
            for t in failed:
                print(f"      • {t}")
        print(f"{'='*60}\n")

        # ── UI summary ────────────────────────────────────────────────────────
        if failed:
            st.warning(f"⚠️ 67 Ka Funda: {ok_count}/{total} succeeded, {len(failed)} failed. Check terminal for details.")
        else:
            st.success(f"✅ 67 Ka Funda Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1)
        st.rerun()

if st.sidebar.button("📐 Refresh SnR Major (5yr/30%)", use_container_width=True):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        total      = len(formatted_tickers)
        ok_count   = 0; failed = []
        print(f"\n{'='*60}\n📐 SnR Major — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"SnR Major: {ticker} ({i+1}/{total})")
            try:
                tr.SnR_Major_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker); print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ SnR Major COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ SnR Major: {ok_count}/{total} ok, {len(failed)} failed.")
        else:       st.success(f"✅ SnR Major Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("📐 Refresh SnR Swing (1.5yr/10%)", use_container_width=True):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        total      = len(formatted_tickers)
        ok_count   = 0; failed = []
        print(f"\n{'='*60}\n📐 SnR Swing — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"SnR Swing: {ticker} ({i+1}/{total})")
            try:
                tr.SnR_Swing_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker); print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ SnR Swing COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ SnR Swing: {ok_count}/{total} ok, {len(failed)} failed.")
        else:       st.success(f"✅ SnR Swing Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

if st.sidebar.button("📐 Refresh SnR Short (1yr/5%)", use_container_width=True):
    scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
    if scrips is None:
        st.sidebar.error("❌ Google Sheet credentials not found.")
    elif not scrips:
        st.sidebar.warning("⚠️ No tickers found.")
    else:
        from datetime import datetime as _dt
        formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
        prog_bar   = st.sidebar.progress(0)
        status_txt = st.sidebar.empty()
        total      = len(formatted_tickers)
        ok_count   = 0; failed = []
        print(f"\n{'='*60}\n📐 SnR Short — START: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total: {total}\n{'='*60}")
        for i, ticker in enumerate(formatted_tickers):
            status_txt.text(f"SnR Short: {ticker} ({i+1}/{total})")
            try:
                tr.SnR_Short_Strategy(ticker, verbose=False, force_refresh=force_scan)
                ok_count += 1
            except Exception as e:
                failed.append(ticker); print(f"  ❌ {ticker}: {e}")
            prog_bar.progress((i+1)/total)
        prog_bar.empty(); status_txt.empty()
        print(f"{'='*60}\n✅ SnR Short COMPLETE: {ok_count}/{total} ok  |  {len(failed)} failed")
        if failed: [print(f"      • {t}") for t in failed]
        print(f"{'='*60}\n")
        if failed: st.warning(f"⚠️ SnR Short: {ok_count}/{total} ok, {len(failed)} failed.")
        else:       st.success(f"✅ SnR Short Scan Complete — {ok_count}/{total} stocks processed.")
        time.sleep(1); st.rerun()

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
            df.columns = df.columns.str.strip()
            
            try:
                closed_spread = Spread("17WJDJkkHfgnGHq6QV8iXVvau1DEIk_frtXIh-BfBq9Q", sheet="Closed Positions", creds=creds)
                df_closed = closed_spread.sheet_to_df(index=None)
                df_closed.columns = df_closed.columns.str.strip()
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

                # Build sym → latest CMP map from the open positions sheet
                _cmp_map = {}
                if 'CMP' in df.columns:
                    for _, _r in df.iterrows():
                        _s = str(_r.get('Stock Symbol', '')).strip()
                        _c = clean_num(_r.get('CMP', 0))
                        if _s and _c > 0:
                            _cmp_map[_s] = _c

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
                    _cmp = _cmp_map.get(sym, 0.0)

                    def _pct_from_cmp(price_str, cmp=_cmp):
                        try:
                            p = float(str(price_str).replace(',', '').strip())
                            if p > 0 and cmp > 0:
                                return round((p - cmp) / p * 100, 2)
                        except Exception:
                            pass
                        return '-'

                    for strat_label, sig_col, price_col, date_col, env_trigger in _SELL_STRATEGIES:
                        signal_val = str(rec_row.get(sig_col, '')).strip()
                        sell_date  = str(rec_row.get(date_col, '')).strip() if date_col else ''
                        sell_price = str(rec_row.get(price_col, '')).strip() if price_col else ''

                        # Trigger: SELL signal OR (envelope strategy with a populated sell date)
                        is_sell = (signal_val == 'SELL') or (env_trigger and sell_date not in ('', 'nan', 'None', 'NaT'))

                        if is_sell:
                            _sp = sell_price if sell_price not in ('', 'nan', 'None') else '-'
                            sell_rows.append({
                                'Stock':        sym,
                                'Strategy':     strat_label,
                                'CMP':          _cmp if _cmp > 0 else '-',
                                'Sell Price':   _sp,
                                '% from CMP':   _pct_from_cmp(_sp),
                                'Sell Date':    sell_date if sell_date not in ('', 'nan', 'None', 'NaT') else '-',
                                'Signal':       signal_val if signal_val else 'SELL (date)',
                            })

                    # --- SnR SELL signals: scan all channels in *_All_Signals ---
                    _SNR_CONFIGS = [
                        ('SnR Major',  'SnR_Maj_All_Signals', 'SnR_Maj_Run_Date'),
                        ('SnR Swing',  'SnR_Swg_All_Signals', 'SnR_Swg_Run_Date'),
                        ('SnR Short',  'SnR_Sht_All_Signals', 'SnR_Sht_Run_Date'),
                    ]
                    # Deduplicate: per stock, keep best (highest score) entry per unique resistance price
                    _snr_best = {}  # key: (sym, resistance_str) → best row dict
                    for snr_label, all_sig_col, run_date_col in _SNR_CONFIGS:
                        all_sig_str = str(rec_row.get(all_sig_col, '')).strip()
                        run_date    = str(rec_row.get(run_date_col, '')).strip()
                        if all_sig_str in ('', 'nan', 'None'):
                            continue
                        for token in all_sig_str.split('|'):
                            token = token.strip()
                            if not token or not token.startswith('SELL:'):
                                continue
                            try:
                                rest       = token[len('SELL:'):]
                                sup_res    = rest.split('(')[0]
                                resistance = float(sup_res.split('→')[1])
                                support    = float(sup_res.split('→')[0])
                                score      = int(rest.split('sc:')[1].rstrip(')'))
                                key        = (sym, f'{resistance:.2f}')
                                existing   = _snr_best.get(key)
                                if existing is None or score > existing['_score']:
                                    _pct_snr = round((resistance - _cmp) / resistance * 100, 2) if _cmp > 0 else '-'
                                    _snr_best[key] = {
                                        'Stock':        sym,
                                        'Strategy':     f'{snr_label} (sc:{score})',
                                        'CMP':          _cmp if _cmp > 0 else '-',
                                        'Sell Price':   f'{resistance:.2f}',
                                        '% from CMP':   _pct_snr,
                                        'Sell Date':    run_date if run_date not in ('', 'nan', 'None') else '-',
                                        'Signal':       f'SELL @ resistance {resistance:.2f} (sup {support:.2f})',
                                        '_score':       score,
                                    }
                            except Exception:
                                continue
                    for row in _snr_best.values():
                        row.pop('_score', None)
                        sell_rows.append(row)

            df_sell_signals = pd.DataFrame(sell_rows) if sell_rows else pd.DataFrame(
                columns=['Stock', 'Strategy', 'CMP', 'Sell Price', '% from CMP', 'Sell Date', 'Signal']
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
                    # --- Strategy filter ---
                    _all_strategies = sorted(df_sell_signals['Strategy'].unique().tolist())
                    # Group into base names for the multiselect (strip score suffix like "(sc:21)")
                    _base_names = sorted({s.split(' (sc:')[0] for s in _all_strategies})
                    _selected_bases = st.multiselect(
                        "Filter by Strategy",
                        options=_base_names,
                        default=_base_names,
                        key="sell_sig_strat_filter",
                        help="Select which strategies' sell signals to show."
                    )
                    # Apply: keep rows whose base strategy name is selected
                    _filtered_sells = df_sell_signals[
                        df_sell_signals['Strategy'].apply(
                            lambda s: s.split(' (sc:')[0] in _selected_bases
                        )
                    ]
                    st.caption(f"Showing {len(_filtered_sells)} of {len(df_sell_signals)} signals")
                    st.dataframe(
                        _filtered_sells.sort_values(['Stock', '% from CMP'], key=lambda c: pd.to_numeric(c, errors='coerce') if c.name == '% from CMP' else c),
                        hide_index=True,
                        use_container_width=True,
                        height=min(500, 35 + 35 * len(_filtered_sells)),
                        column_config={
                            'CMP':         st.column_config.NumberColumn("CMP", format="%.2f"),
                            '% from CMP':  st.column_config.NumberColumn("% from CMP", format="%.2f%%", help="(Sell Price − CMP) / Sell Price × 100"),
                        }
                    )


        except Exception as e:
            st.error(f"Failed to fetch or process data: {e}")

if st.sidebar.button("Check current status of stocks"):
    show_open_positions()

# --- Helper: Load Data ---
# Note: valid_tickers is now prepared at startup (line ~100) to ensure indices are available for all strategy cards


# --- Helper: Apply Filters & Calculate Cols ---
# Note: Capitalization and CS Score are now computed at startup (line ~108) so they're
# available before any button handler (e.g. Refresh All) calls run_telegram_reports.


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
        "Fantastic", "52Wk HL", "Envelope", "Super", "RSI-20", "Bollinger", "Knoxville", "SMA", "67 Ka Funda", "SnR Major", "SnR Swing", "SnR Short", "Bullish Engulfing", "Bearish Engulfing", "Doji Buy", "Doji Short"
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

    with research_tabs[8]:
        s67_hist_filtered = filter_history_data(sattar_67_hist_data, index_stocks, hist_start_date, hist_end_date)
        st.dataframe(s67_hist_filtered, use_container_width=True, hide_index=True)

    with research_tabs[9]:
        snr_maj_filtered = filter_history_data(snr_major_hist_data, index_stocks, hist_start_date, hist_end_date)
        if not snr_maj_filtered.empty:
            st.caption(f"📐 {len(snr_maj_filtered)} major S/R pairs across {snr_maj_filtered['Ticker'].nunique()} stocks (5yr / 30%)")
        st.dataframe(snr_maj_filtered, use_container_width=True, hide_index=True)

    with research_tabs[10]:
        snr_swg_filtered = filter_history_data(snr_swing_hist_data, index_stocks, hist_start_date, hist_end_date)
        if not snr_swg_filtered.empty:
            st.caption(f"📐 {len(snr_swg_filtered)} swing S/R pairs across {snr_swg_filtered['Ticker'].nunique()} stocks (1.5yr / 10%)")
        st.dataframe(snr_swg_filtered, use_container_width=True, hide_index=True)

    with research_tabs[11]:
        snr_sht_filtered = filter_history_data(snr_short_hist_data, index_stocks, hist_start_date, hist_end_date)
        if not snr_sht_filtered.empty:
            st.caption(f"📐 {len(snr_sht_filtered)} short S/R pairs across {snr_sht_filtered['Ticker'].nunique()} stocks (1yr / 5%)")
        st.dataframe(snr_sht_filtered, use_container_width=True, hide_index=True)

    with research_tabs[12]:
        be_hist_filtered = filter_history_data(be_hist_data, index_stocks, hist_start_date, hist_end_date)
        if not be_hist_filtered.empty and 'Sell_Date' in be_hist_filtered.columns:
            be_hist_filtered = be_hist_filtered[be_hist_filtered['Sell_Date'].notna() & (be_hist_filtered['Sell_Date'].astype(str).str.strip() != "")]
        st.dataframe(be_hist_filtered, use_container_width=True, hide_index=True)

    with research_tabs[13]:
        br_hist_filtered = filter_history_data(br_hist_data, index_stocks, hist_start_date, hist_end_date)
        if not br_hist_filtered.empty and 'Sell_Date' in br_hist_filtered.columns:
            br_hist_filtered = br_hist_filtered[br_hist_filtered['Sell_Date'].notna() & (br_hist_filtered['Sell_Date'].astype(str).str.strip() != "")]
        st.dataframe(br_hist_filtered, use_container_width=True, hide_index=True)

    with research_tabs[14]:
        db_hist_filtered = filter_history_data(db_hist_data, index_stocks, hist_start_date, hist_end_date)
        if not db_hist_filtered.empty and 'Sell_Date' in db_hist_filtered.columns:
            db_hist_filtered = db_hist_filtered[db_hist_filtered['Sell_Date'].notna() & (db_hist_filtered['Sell_Date'].astype(str).str.strip() != "")]
        st.dataframe(db_hist_filtered, use_container_width=True, hide_index=True)

    with research_tabs[15]:
        ds_hist_filtered = filter_history_data(ds_hist_data, index_stocks, hist_start_date, hist_end_date)
        if not ds_hist_filtered.empty and 'Sell_Date' in ds_hist_filtered.columns:
            ds_hist_filtered = ds_hist_filtered[ds_hist_filtered['Sell_Date'].notna() & (ds_hist_filtered['Sell_Date'].astype(str).str.strip() != "")]
        st.dataframe(ds_hist_filtered, use_container_width=True, hide_index=True)

    st.stop() # Stop rendering the rest of the dashboard

# --- Section: Filters ---
with st.expander("Fundamental Filters", expanded=True):
    st.caption("Apply high-level group filters or specific fundamental metrics from Sheet.")
    
    # Stock Group Selection
    group_col1, group_col2 = st.columns([1, 2])
    with group_col1:
         stock_group = st.radio("Select Stock Group", ["All Stocks", "Super 45", "Good 45", "Recommendations LC", "Recommendations MC", "Recommendations SC"], horizontal=True)
    with group_col2:
         strict_mode = st.checkbox(
             "🔒 Strict (3Yr High filter)",
             value=st.session_state.get('strict_mode', False),
             key='strict_mode',
             help="LC ≤ −20% | MC ≤ −35% | SC/Unknown ≤ −45% from 3-Year High. Missing values treated as −60% (pass)."
         )
    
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

    # Add Indices/FnO filter at the top - radio button
    df_col, refresh_col = st.columns([4, 1])
    with df_col:
        indices_filter = st.radio("Display Filter:", ["All", "Stocks Only", "Indices Only", "FnO Only"],
                                  index=0, horizontal=True, key="indices_display_filter",
                                  help="Choose what to display: All tickers, only stocks, only indices, or only F&O-eligible stocks")
    with refresh_col:
        st.markdown("&nbsp;")  # vertical spacer to align with radio
        if st.button("🔄 Refresh FnO List", help="Fetch the latest F&O stock list from NSE (click ~once a week)"):
            with st.spinner("Fetching F&O stock list from NSE..."):
                fno_list = tr.fetch_fno_stocks_from_nse()
            if fno_list:
                st.success(f"Refreshed: {len(fno_list)} F&O stocks cached.")
            else:
                st.error("Failed to refresh F&O list from NSE. Check logs.")

    fno_cache_ts = tr.get_fno_cache_timestamp()
    if fno_cache_ts:
        st.caption(f"F&O list last refreshed: {fno_cache_ts}")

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
    
    # Ensure scrip_clean exists on filtered_master (may be absent if loaded from cache without it)
    if 'scrip_clean' not in filtered_master.columns:
        if 'scrip' in filtered_master.columns:
            filtered_master['scrip_clean'] = filtered_master['scrip'].astype(str).str.strip()
        else:
            filtered_master['scrip_clean'] = ""

    # Apply General Group Filter
    if stock_group == "Super 45":
        filtered_master = filtered_master[filtered_master['scrip_clean'].isin(SUPER_45)]
    elif stock_group == "Good 45":
        filtered_master = filtered_master[filtered_master['scrip_clean'].isin(GOOD_45)]
    elif stock_group.startswith("Recommendations"):
        cap = stock_group.split()[-1] # "LC", "MC", "SC"
        valid_recs = get_telegram_recommendation_tickers(cap, rec_data, master_df, strict=strict_mode)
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

    # Apply Strict 3Yr High filter if enabled
    if strict_mode and not filtered_master.empty:
        cap_col_master = 'Capitalization' if 'Capitalization' in filtered_master.columns else None
        pct_col_master = 'Pct_From_3Yr_High' if 'Pct_From_3Yr_High' in filtered_master.columns else None
        if pct_col_master:
            # Master sheet may store pct in a column named differently; merge from rec_data if needed
            pass  # handled below via rec_data join
        # Join Pct_From_3Yr_High from rec_data into filtered_master for filtering
        if not rec_data.empty and 'Pct_From_3Yr_High' in rec_data.columns:
            _rec_pct = rec_data[['Ticker', 'Pct_From_3Yr_High']].copy()
            _rec_pct['_clean_r'] = _rec_pct['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            _rec_pct = _rec_pct.drop_duplicates('_clean_r').set_index('_clean_r')['Pct_From_3Yr_High']
            filtered_master['_pct3yr_tmp'] = filtered_master['scrip_clean'].map(_rec_pct)
            filtered_master = apply_strict_3yr_filter(
                filtered_master,
                cap_col=cap_col_master if cap_col_master else '_missing_cap',
                pct_col='_pct3yr_tmp'
            )
            filtered_master = filtered_master.drop(columns=['_pct3yr_tmp'], errors='ignore')
        st.caption(f"🔒 Strict filter applied → {len(filtered_master)} stocks remaining")

    # Update valid tickers based on filters
    # Start with filtered stocks from master_df
    filtered_stocks = []
    if 'scrip_clean' in filtered_master.columns:
        filtered_stocks = filtered_master['scrip_clean'].tolist()
    
    # Apply Indices display filter to determine final valid_tickers
    try:
        indices = tr.get_nse_indices()
        indices_clean = [idx.replace('NSE:', '').replace('-EQ', '').strip() for idx in indices]
        
        if indices_filter == "All":
            # Combine filtered stocks + all indices
            valid_tickers = filtered_stocks + indices_clean
            print(f"ℹ️ All: Showing {len(filtered_stocks)} stocks + {len(indices_clean)} indices = {len(valid_tickers)} total")
        
        elif indices_filter == "Stocks Only":
            # Only filtered stocks, no indices
            valid_tickers = filtered_stocks
            print(f"ℹ️ Stocks Only: Showing {len(valid_tickers)} stocks")
        
        elif indices_filter == "Indices Only":
            # Only indices, no stocks
            valid_tickers = indices_clean
            print(f"ℹ️ Indices Only: Showing {len(valid_tickers)} indices")

        elif indices_filter == "FnO Only":
            # Only filtered stocks that are F&O-eligible
            fno_tickers = tr.get_fno_stocks()
            fno_clean = {t.replace('NSE:', '').replace('-EQ', '').strip() for t in fno_tickers}
            valid_tickers = [s for s in filtered_stocks if s in fno_clean]
            print(f"ℹ️ FnO Only: Showing {len(valid_tickers)} F&O stocks")
    except Exception as e:
        print(f"⚠️ Error applying indices filter: {e}")
        valid_tickers = filtered_stocks  # Fallback to stocks only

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
    st.rerun()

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
                        'Cap_Type', 'RSI_at_Buy', 'Dist_from_High_at_Buy', 'pct_Buy_from_52week_high',
                        'Stop_Price', 'Exit_Type', 'Pct_From_52W_High']
        # Filter cols that exist
        cols = [c for c in display_cols if c in ticker_hist_df.columns]
        st.dataframe(ticker_hist_df[cols], use_container_width=True)
    else:
        st.info("No historical trades recorded.")

# --- Helper: render a "open full-size chart in new tab" link for a matplotlib figure ---
def _chart_new_tab_link(fig, label="🔗 Open Full-Size Chart in New Tab"):
    import io
    import base64
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode()
    html_content = (
        "<html><head><title>Chart</title></head>"
        "<body style='margin:0;background:#111'>"
        f"<img src='data:image/png;base64,{img_b64}' style='width:100%;display:block;'>"
        "</body></html>"
    )
    html_b64 = base64.b64encode(html_content.encode()).decode()
    st.markdown(
        f'<a href="data:text/html;base64,{html_b64}" target="_blank">{label}</a>',
        unsafe_allow_html=True,
    )

# --- Helper: 2y/5y range filter for chart dialogs. Returns days to display. ---
def _chart_range_days(key_suffix):
    choice = st.radio(
        "Range", ["2 Years", "5 Years"], index=1, horizontal=True,
        key=f"chart_range_{key_suffix}"
    )
    return 730 if choice == "2 Years" else 1825

# --- Helper: SnR prefix per strategy key ---
SNR_COL_PREFIX = {
    'snr_major_strategy': 'SnR_Maj',
    'snr_swing_strategy': 'SnR_Swg',
    'snr_short_strategy': 'SnR_Sht',
}

# All strategies selectable as chart overlays, and their checkbox labels.
CHART_STRATEGY_ORDER = [
    'snr_major_strategy', 'snr_swing_strategy', 'snr_short_strategy',
    'env_strategy', 'sma_strategy', 'super_strategy', 'knoxville_strategy',
]
CHART_STRATEGY_LABELS = {
    'snr_major_strategy': 'SnR Major',
    'snr_swing_strategy': 'SnR Swing',
    'snr_short_strategy': 'SnR Short',
    'env_strategy': 'Envelope',
    'sma_strategy': 'SMA',
    'super_strategy': 'Super',
    'knoxville_strategy': 'Knoxville',
}

# --- Unified "See on Chart" Popup: overlay any combination of strategies ---
@st.dialog("Price Chart", width="large")
def show_unified_chart_dialog(ticker, origin_key):
    import mplfinance as mpf

    st.caption(f"Price Chart for {ticker}")

    range_days = _chart_range_days(f"unified_{ticker}")

    full_ticker = f"NSE:{ticker}-EQ"
    # Fetch generous lookback so SMA200 / 200-week SMA are warmed up regardless
    # of which overlays end up checked; the displayed window is trimmed below.
    candles = tr.stockname(full_ticker, 1440, 3650, allow_fetch=False)

    if candles is None or candles.empty:
        st.info("No price history available for this ticker.")
        return

    candles = candles.sort_index()
    candles.columns = [c.lower() for c in candles.columns]
    if 'close' not in candles.columns:
        st.info("No close price data available for this ticker.")
        return

    candles['sma20'] = candles['close'].rolling(window=20, min_periods=1).mean()
    candles['sma50'] = candles['close'].rolling(window=50, min_periods=1).mean()
    candles['sma200'] = candles['close'].rolling(window=200, min_periods=1).mean()

    # Envelope (TradingView "Env" indicator, daily chart): Length=200, Percent=10,
    # Source=Close, Exponential=off — a plain 200-day SMA of Close ±10%.
    candles['env_mid'] = candles['sma200']
    candles['env_high'] = candles['env_mid'] * 1.10
    candles['env_low'] = candles['env_mid'] * 0.90

    cutoff = candles.index.max() - pd.Timedelta(days=range_days)
    plot_df = candles[candles.index >= cutoff].copy()
    ohlc_cols = {'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'}
    plot_df = plot_df.rename(columns=ohlc_cols)

    st.caption(f"Showing {plot_df.index.min().date()} to {plot_df.index.max().date()} ({len(plot_df)} candles)")

    plot_start, plot_end = plot_df.index.min(), plot_df.index.max()

    def _nearest_in_range(d):
        if pd.isna(d) or d < plot_start or d > plot_end:
            return None
        pos = plot_df.index.get_indexer([d], method='nearest')[0]
        return plot_df.index[pos]

    # --- Top-level: which strategies to overlay on this one chart ---
    st.markdown("**Select strategies to overlay:**")
    strat_cols = st.columns(len(CHART_STRATEGY_ORDER))
    checked_strats = {}
    for col, sk in zip(strat_cols, CHART_STRATEGY_ORDER):
        with col:
            # Knoxville previously auto-showed whenever an SnR chart was opened —
            # keep that as its default here too, otherwise off.
            default_checked = (sk == origin_key) or (sk == 'knoxville_strategy' and origin_key in SNR_COL_PREFIX)
            checked_strats[sk] = st.checkbox(
                CHART_STRATEGY_LABELS[sk], value=default_checked,
                key=f"unified_chart_strat_{ticker}_{sk}"
            )

    st.divider()

    addplots = []
    hlines, hcolors, hstyles = [], [], []
    line_segments, line_colors = [], []
    caption_parts = []
    show_sma200 = False

    # --- SnR overlays: one sub-checkbox per S/R channel found for this ticker ---
    for sk in ('snr_major_strategy', 'snr_swing_strategy', 'snr_short_strategy'):
        if not checked_strats.get(sk):
            continue
        prefix = SNR_COL_PREFIX[sk]
        support_col, resistance_col = f'{prefix}_Support', f'{prefix}_Resistance'
        all_sig_col = f'{prefix}_All_Signals'

        rows_df = pd.DataFrame()
        if not rec_data.empty and 'Ticker' in rec_data.columns and all_sig_col in rec_data.columns:
            rd = rec_data.copy()
            rd['_clean_t'] = rd['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            rd = rd[rd['_clean_t'] == ticker]
            rows_df = expand_snr_all_signals(rd, prefix)

        if rows_df.empty or support_col not in rows_df.columns:
            st.caption(f"_{CHART_STRATEGY_LABELS[sk]}: no S/R channel found for {ticker}._")
            continue

        # Default channel = whatever row that strategy's own table last had
        # selected (if it matches this ticker); else the first/top channel.
        origin_row = st.session_state.get(f"{sk}_select_row")
        default_key = None
        if origin_row and origin_row.get('_clean_t') == ticker:
            try:
                default_key = (round(float(origin_row.get(support_col)), 4), round(float(origin_row.get(resistance_col)), 4))
            except (TypeError, ValueError):
                default_key = None

        st.markdown(f"**{CHART_STRATEGY_LABELS[sk]} — select S/R channel(s):**")
        seen_keys = set()
        for i, r in rows_df.reset_index(drop=True).iterrows():
            sup, res = r.get(support_col), r.get(resistance_col)
            try:
                key = (round(float(sup), 4), round(float(res), 4))
            except (TypeError, ValueError):
                continue
            if key in seen_keys:
                continue
            seen_keys.add(key)

            sig = r.get(f'{prefix}_Signal', '')
            score = r.get(f'{prefix}_Score', '')
            label = f"Support {sup} → Resistance {res}" + (f" | {sig}" if sig and str(sig) != 'nan' else "") + (f" (score {score})" if pd.notna(score) else "")
            checked_default = (key == default_key) if default_key is not None else (i == 0)
            if st.checkbox(label, value=checked_default, key=f"unified_snr_channel_{sk}_{ticker}_{i}"):
                hlines.append(float(sup)); hcolors.append('green'); hstyles.append('--')
                hlines.append(float(res)); hcolors.append('red'); hstyles.append('--')
        caption_parts.append(f"🟢 {CHART_STRATEGY_LABELS[sk]} Support   🔴 {CHART_STRATEGY_LABELS[sk]} Resistance")

    # --- Envelope overlay ---
    if checked_strats.get('env_strategy'):
        addplots.append(mpf.make_addplot(plot_df['env_mid'], color='orange', width=1.2, panel=0, label='200-Day SMA'))
        addplots.append(mpf.make_addplot(plot_df['env_high'], color='red', linestyle='--', width=1, panel=0, label='Upper Envelope (+10%)'))
        addplots.append(mpf.make_addplot(plot_df['env_low'], color='green', linestyle='--', width=1, panel=0, label='Lower Envelope (-10%)'))
        caption_parts.append("🟠 200-Day SMA   🔴 Upper Envelope (+10%)   🟢 Lower Envelope (-10%)")

    # --- SMA overlay ---
    if checked_strats.get('sma_strategy'):
        addplots.append(mpf.make_addplot(plot_df['sma20'], color='dodgerblue', width=1, panel=0, label='SMA 20'))
        addplots.append(mpf.make_addplot(plot_df['sma50'], color='orange', width=1, panel=0, label='SMA 50'))
        show_sma200 = True
        caption_parts.append("🔵 SMA 20   🟠 SMA 50")

        if not sma_hist_data.empty and 'Ticker' in sma_hist_data.columns:
            sma_t = sma_hist_data.copy()
            sma_t['_clean_t'] = sma_t['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            sma_t = sma_t[sma_t['_clean_t'] == ticker]
            if not sma_t.empty and 'Buy Date' in sma_t.columns and 'Buy Price' in sma_t.columns:
                buy_markers = pd.Series(np.nan, index=plot_df.index)
                for _, r in sma_t.iterrows():
                    bd = pd.to_datetime(r.get('Buy Date'), errors='coerce')
                    if pd.notna(bd) and bd in buy_markers.index:
                        buy_markers.loc[bd] = r.get('Buy Price')
                if buy_markers.notna().any():
                    addplots.append(mpf.make_addplot(buy_markers, type='scatter', markersize=60, marker='o', color='green', panel=0))
                    caption_parts.append("🟢 SMA BUY")

    # --- Super overlay: one sub-checkbox per trade ---
    if checked_strats.get('super_strategy'):
        show_sma200 = True
        sup_t = pd.DataFrame()
        if not super_hist_data.empty and 'Ticker' in super_hist_data.columns:
            sup_t = super_hist_data.copy()
            sup_t['_clean_t'] = sup_t['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            sup_t = sup_t[sup_t['_clean_t'] == ticker].copy()
            sup_t['_buy_dt'] = pd.to_datetime(sup_t['Buy_Date'], errors='coerce')
            if 'Rally_Start_Date' in sup_t.columns:
                sup_t['_line_start_dt'] = pd.to_datetime(sup_t['Rally_Start_Date'], errors='coerce')
            else:
                sup_t['_line_start_dt'] = pd.NaT
            sup_t['_line_start_dt'] = sup_t['_line_start_dt'].fillna(sup_t['_buy_dt'])
            sup_t = sup_t[sup_t['_buy_dt'].notna()].sort_values('_buy_dt', ascending=False)

        if not sup_t.empty:
            st.markdown("**Super — select trade(s) to show:**")
            for i, (_, r) in enumerate(sup_t.iterrows()):
                bd = r['_buy_dt']
                sd = pd.to_datetime(r.get('Sell_Date'), errors='coerce')
                status = f"closed {sd.date()}" if pd.notna(sd) else "open"
                label = f"Buy {bd.date()} @ {r.get('Buy_Price')} → Target {r.get('Target_Price')} ({status})"
                checked_default = (i == 0)
                if st.checkbox(label, value=checked_default, key=f"unified_super_trade_{ticker}_{i}"):
                    end_d = sd if pd.notna(sd) else plot_end
                    start_pt = _nearest_in_range(r['_line_start_dt'])
                    end_pt = _nearest_in_range(end_d)
                    if start_pt is None or end_pt is None or start_pt == end_pt:
                        continue
                    buy_price, target_price = r.get('Buy_Price'), r.get('Target_Price')
                    if pd.notna(buy_price):
                        line_segments.append([(start_pt, float(buy_price)), (end_pt, float(buy_price))])
                        line_colors.append('lightgreen')
                    if pd.notna(target_price):
                        line_segments.append([(start_pt, float(target_price)), (end_pt, float(target_price))])
                        line_colors.append('lightcoral')
            caption_parts.append("🟩 Buy Price   🟥 Target Price (per trade's own window)")

    if show_sma200:
        addplots.append(mpf.make_addplot(plot_df['sma200'], color='purple', width=1, panel=0, label='SMA 200'))
        caption_parts.append("🟣 SMA 200")

    # --- Knoxville Divergence overlay: anchor→signal lines, like TradingView ---
    if checked_strats.get('knoxville_strategy') and not kv_hist_data.empty and 'Ticker' in kv_hist_data.columns:
        kv_t = kv_hist_data.copy()
        kv_t['_clean_t'] = kv_t['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
        kv_t = kv_t[kv_t['_clean_t'] == ticker]

        if not kv_t.empty:
            buy_markers = pd.Series(np.nan, index=plot_df.index)
            sell_markers = pd.Series(np.nan, index=plot_df.index)

            has_buy_anchor = {'Buy_Date', 'Buy_Price', 'Buy_Anchor_Date', 'Buy_Anchor_Price'} <= set(kv_t.columns)
            has_sell_anchor = {'Sell_Date', 'Sell_Price', 'Sell_Anchor_Date', 'Sell_Anchor_Price'} <= set(kv_t.columns)

            for _, r in kv_t.iterrows():
                if has_buy_anchor:
                    bd = _nearest_in_range(pd.to_datetime(r.get('Buy_Date'), errors='coerce'))
                    bad = _nearest_in_range(pd.to_datetime(r.get('Buy_Anchor_Date'), errors='coerce'))
                    bp, bap = r.get('Buy_Price'), r.get('Buy_Anchor_Price')
                    if bd is not None:
                        buy_markers.loc[bd] = bp
                    if bd is not None and bad is not None and pd.notna(bp) and pd.notna(bap):
                        line_segments.append([(bad, bap), (bd, bp)])
                        line_colors.append('lime')

                if has_sell_anchor:
                    sd = _nearest_in_range(pd.to_datetime(r.get('Sell_Date'), errors='coerce'))
                    sad = _nearest_in_range(pd.to_datetime(r.get('Sell_Anchor_Date'), errors='coerce'))
                    sp, sap = r.get('Sell_Price'), r.get('Sell_Anchor_Price')
                    if sd is not None:
                        sell_markers.loc[sd] = sp
                    if sd is not None and sad is not None and pd.notna(sp) and pd.notna(sap):
                        line_segments.append([(sad, sap), (sd, sp)])
                        line_colors.append('fuchsia')

            if buy_markers.notna().any():
                addplots.append(mpf.make_addplot(buy_markers, type='scatter', markersize=20, marker='o', color='lime', panel=0))
            if sell_markers.notna().any():
                addplots.append(mpf.make_addplot(sell_markers, type='scatter', markersize=20, marker='o', color='fuchsia', panel=0))
            caption_parts.append("🟢 Knoxville BUY divergence   🟣 Knoxville SELL divergence")

    plot_kwargs = dict(
        type='candle',
        style='yahoo',
        volume='Volume' in plot_df.columns,
        title=ticker,
        returnfig=True,
        figsize=(12, 6),
        datetime_format='%Y-%m',
        xrotation=45,
        tight_layout=True,
    )
    if hlines:
        plot_kwargs['hlines'] = dict(hlines=hlines, colors=hcolors, linestyle=hstyles, linewidths=1)
    if addplots:
        plot_kwargs['addplot'] = addplots
    if line_segments:
        plot_kwargs['alines'] = dict(alines=line_segments, colors=line_colors, linewidths=0.9)

    fig, _ = mpf.plot(
        plot_df[[c for c in ['Open', 'High', 'Low', 'Close', 'Volume'] if c in plot_df.columns]],
        **plot_kwargs
    )
    if caption_parts:
        st.caption("   ".join(caption_parts))
    _chart_new_tab_link(fig)
    st.pyplot(fig)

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
            
            # --- Calculate Average Gains and Days ---
            col_map = {
                'fantastic': ('Date of Buy', 'Date of Sell', 'Buy Price', 'Sell Price'),
                'hl_strategy': ('Low Found Date', 'High Found Date', 'Low Found Price', 'High Found Price'),
                'env_strategy': ('Buy Date', 'Sell Date', 'Buy Price', 'Sell Price'),
                'super_strategy': ('Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price'),
                'rsi20_strategy': ('Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price'),
                'bb_strategy': ('Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price'),
                'knoxville_strategy': ('Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price'),
                'sma_strategy': ('Buy Date', 'Sell Date', 'Buy Price', 'Sell Price'),
                'sattar_67_strategy': ('Entry_Date', 'Exit_Date', 'Entry_Price', 'Exit_Price'),
                'be_strategy': ('Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price'),
                # SnR Major/Swing: CS = number of distinct S/R level pairs per ticker
                'snr_major_strategy': None,
                'snr_swing_strategy': None,
                'snr_short_strategy': None,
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
                        valid_closed['Gain %'] = ((valid_closed[s_price_col] / valid_closed[b_price_col]) - 1) * 100
                        metrics_avg = valid_closed.groupby('_clean_h').agg({
                            'Gain %': 'mean',
                            '_days': 'mean'
                        }).reset_index()
                        metrics_avg.columns = ['_clean_h', 'Avg Gains %', 'Avg Days']
                        data = data.merge(metrics_avg, left_on='_clean_t', right_on='_clean_h', how='left').drop(columns=['_clean_h'])
                    else:
                        data['Avg Gains %'] = 0.0
                        data['Avg Days'] = 0.0
                else:
                    data['Avg Gains %'] = 0.0
                    data['Avg Days'] = 0.0
            else:
                data['Avg Gains %'] = 0.0
                data['Avg Days'] = 0.0
            
            data['Avg Gains %'] = data['Avg Gains %'].fillna(0.0).round(1)
            data['Avg Days'] = data['Avg Days'].fillna(0.0).round(1)
            # ------------------------------

            if active_sell_col:
                # Count records where sell date is not null
                closed_trades = h_tmp[h_tmp[active_sell_col].notna() & (h_tmp[active_sell_col].astype(str).str.strip() != "")]
                cs_counts = closed_trades.groupby('_clean_h').size().reset_index(name='CS')
                data = data.merge(cs_counts, left_on='_clean_t', right_on='_clean_h', how='left').drop(columns=['_clean_h'])
            elif key_prefix in ('snr_major_strategy', 'snr_swing_strategy', 'snr_short_strategy'):
                # CS is pre-populated per-channel (score) via expand_snr_all_signals().
                # Only fall back to history row count if CS not already in data.
                if 'CS' not in data.columns:
                    cs_counts = h_tmp.groupby('_clean_h').size().reset_index(name='CS')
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
            
            has_chart_btn = key_prefix in CHART_STRATEGY_LABELS
            hdr_b1, hdr_b2, hdr_b3 = st.columns(3) if has_chart_btn else (*st.columns(2), None)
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
            if has_chart_btn:
                with hdr_b3:
                    if st.button("📈 See on Chart", key=f"{key_prefix}_btn_chart", help="Show this ticker on a chart, with checkboxes for any strategy's signals", use_container_width=True):
                        _sel_t = st.session_state.get(f"{key_prefix}_select")
                        if _sel_t:
                            show_unified_chart_dialog(_sel_t, key_prefix)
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
                # Prepend CS and new metrics to the columns list
                new_cols = []
                if 'Avg Gains %' in data.columns:
                    new_cols.append('Avg Gains %')
                if 'Avg Days' in data.columns:
                    new_cols.append('Avg Days')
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
                    common_metrics = ['CS', 'Avg Gains %', 'Avg Days']
                    keywords = ['pct', '%', 'gain', 'dist', 'cs', 'cagr', 'days']
                    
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
                
                # 2. Confidence Score (CS) or Days - Ensure integer/rounded number
                if c in ('CS', 'Avg Days'):
                    data[c] = pd.to_numeric(data[c], errors='coerce').fillna(0).astype(float if c == 'Avg Days' else int)
                    col_cfg[c] = st.column_config.NumberColumn(format="%d" if c == 'CS' else "%.1f")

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
                    # Remember the exact clicked row (not just the ticker) so that
                    # tickers with multiple S/R channels (SnR strategies) resolve
                    # to the row the user actually selected, not just the first match.
                    st.session_state[f"{key_prefix}_select_row"] = data.iloc[row_idx].to_dict()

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
    - **Logic**: Port of Rob Booker's Knoxville Divergence (RB_KnoxDiv). Bars Back=150, RSI Period=21, Momentum Period=20 (ROC%). Both the signal bar and the anchor bar must be new 20-bar highs/lows.
    - **Signals BUY (Bullish KD) when**: Price makes a new 20-bar Low, an anchor bar is found (first match within 5-150 bars back) that is ALSO a new 20-bar Low with a higher ROC% than the current bar's, RSI(21) was < 30 somewhere between the anchor and now, and the current Low is below the anchor's Low.
    - **Signals SELL (Bearish KD) when**: Price makes a new 20-bar High, an anchor bar is found (first match within 5-150 bars back) that is ALSO a new 20-bar High with a lower ROC% than the current bar's, RSI(21) was > 70 somewhere between the anchor and now, and the current High is above the anchor's High.
    - **Goal**: Identify true price/momentum divergence (price making a new extreme while momentum doesn't confirm it) at trend exhaustion and reversal points.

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

if st.sidebar.button("🚀 Send Signal Report to Telegram", use_container_width=True):
    run_telegram_reports(tg_token, tg_chat_id, rec_data, master_df, strict=strict_mode)

# --- Main Layout ---
focus_strategy = st.session_state.get('focus_strategy')

if not focus_strategy:
    row1 = st.columns(3)
    row2 = st.columns(3)
    row3 = st.columns(3)
    row4 = st.columns(3)
    row5 = st.columns(3)
    row6 = st.columns(3)
else:
    row1 = [st.container() for _ in range(3)]
    row2 = [st.container() for _ in range(3)]
    row3 = [st.container() for _ in range(3)]
    row4 = [st.container() for _ in range(3)]
    row5 = [st.container() for _ in range(3)]
    row6 = [st.container() for _ in range(3)]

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
                     
    draw_strategy_card("Fantastic Strategy", fantastic_df, hist_data, "fantastic", 
                       columns=['Ticker', 'Pct_Buy_From_CMP', 'Pct_From_52W_High', 'Pct_From_3Yr_High', 'Signal Type', 'Fantastic_Buy_Price', 'Fantastic_Sell_Price', 'Buy Date', 'Sell Date'],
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
                 
    draw_strategy_card("52 Week High Low", hl_buy_df, hl_hist_data, "hl_strategy",
                       columns=['Ticker', 'Pct_low_From_CMP', 'Pct_high_From_CMP', 'Pct_From_52W_High', 'Pct_From_3Yr_High', 'Signal Type', 'Buy Date', 'HighLow_Buy_Price', 'HighLow_Target_Price', 'Sell Date', 'HighLow_Sell_Price'],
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

    draw_strategy_card("Envelope Strategy", env_buy_df, env_hist_data, "env_strategy",
                       columns=['Ticker', 'Pct_Buy_From_CMP', 'Pct_From_52W_High', 'Pct_From_3Yr_High', 'Envelope_Signal', 'Envelope_Buy_Price', 'Envelope_Sell_Price', 'Buy Date', 'Sell Date'],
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

    draw_strategy_card(
        "⚡ Super Strategy (20% Rally)",
        super_buy_df,
        super_hist_data,
        "super_strategy",
        columns=[
            'Ticker', 'pct_buy_from_CMP', 'Super_Signal', 'Super_RS_Price', 'Super_Target_Price',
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

    draw_strategy_card(
        "🔵 Bollinger Band Strategy",
        bb_buy_df,
        bb_hist_data,
        "bb_strategy",
        columns=[
            'Ticker', 'BB_Pct_Buy_From_CMP', 'BB_Pct_from_52W_High', 'BB_Pct_from_3Yr_High', 'BB_Signal', 'BB_Lower (BUY)', 'BB_Upper (SELL)',
            'BB_Buy_Date', 'BB_Sell_Date'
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
            kv_buy_df['Sell Date'] = kv_buy_df['KV_Sell_Date'] if 'KV_Sell_Date' in kv_buy_df.columns else ""

    draw_strategy_card(
        "🟢 Knoxville Strategy",
        kv_buy_df,
        kv_hist_data,
        "knoxville_strategy",
        columns=[
            'Ticker', 'KV_Pct_Buy_From_CMP', 'KV_Pct_from_52W_High', 'KV_Pct_from_3Yr_High',
            'KV_Signal', 'KV_RSI', 'KV_Mom', 'Buy Date', 'Sell Date'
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

    draw_strategy_card(
        "📈 SMA Strategy",
        sma_buy_df,
        sma_hist_data,
        "sma_strategy",
        columns=[
            'Ticker', 'SMA_Pct_Buy_From_CMP', 'SMA_Signal', 'SMA_Buy_Price', 'SMA_Sell_Price',
            'Buy Date', 'SMA_Sell_Date', 'SMA_Pct_from_52W_High', 'SMA_Pct_from_3Yr_High'
        ],
        help_text="Uses 20, 50, and 200 SMA for trend exhaustion and reversal signals.",
        date_col='SMA_Last_Processed_Date',
        sig_col_name='SMA_Signal'
    )

with row3[2]:
    # 67 Ka Funda Card
    s67_buy_df = pd.DataFrame()
    if not rec_data.empty and 'S67_Signal' in rec_data.columns:
        raw_s67 = rec_data[rec_data['S67_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_s67['clean_ticker'] = raw_s67['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            s67_buy_df = raw_s67[raw_s67['clean_ticker'].isin(valid_tickers)]
        else:
            s67_buy_df = raw_s67 if master_df.empty else pd.DataFrame()

        if not s67_buy_df.empty:
            s67_buy_df['Buy Date'] = s67_buy_df.get('S67_Entry_Date', '')

    draw_strategy_card(
        "🔴 67 Ka Funda",
        s67_buy_df,
        sattar_67_hist_data,
        "sattar_67_strategy",
        columns=[
            'Ticker', 'S67_Signal', 'S67_Entry_Price', 'S67_Pct_Down_At_Entry',
            'S67_Pct_From_Entry_CMP', 'S67_Target_Price', 'Buy Date',
            'S67_Curr_Pct_From_3Yr_High'
        ],
        help_text="Buys when a stock is ≥67% below its 3-year high. Sells when it recovers to 50% of that high.",
        date_col='S67_Run_Date',
        sig_col_name='S67_Signal'
    )

with row4[0]:
    # SnR Major Card (5yr / 30%)
    snr_maj_df = pd.DataFrame()
    if not rec_data.empty and 'SnR_Maj_Signal' in rec_data.columns:
        raw_snr_maj = rec_data[rec_data['SnR_Maj_Signal'].isin(['BUY', 'SELL', 'WATCH'])].copy()
        if valid_tickers:
            raw_snr_maj['clean_ticker'] = raw_snr_maj['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            snr_maj_df = raw_snr_maj[raw_snr_maj['clean_ticker'].isin(valid_tickers)]
        else:
            snr_maj_df = raw_snr_maj if master_df.empty else pd.DataFrame()
    # Expand: one row per channel, CS = that channel's score
    snr_maj_df = expand_snr_all_signals(snr_maj_df, 'SnR_Maj')

    draw_strategy_card(
        "📐 SnR Major (5yr / 30%)",
        snr_maj_df,
        snr_major_hist_data,
        "snr_major_strategy",
        columns=[
            'Ticker', 'SnR_Maj_Signal', 'Pct_From_52W_High', 'Pct_From_3Yr_High',
            'SnR_Maj_Support', 'SnR_Maj_Resistance',
            'SnR_Maj_Pct_From_Support', 'SnR_Maj_Pct_From_Resistance',
            'SnR_Maj_Channel_Gain_Pct', 'SnR_Maj_Score', 'SnR_Maj_CMP'
        ],
        help_text="Structural S/R zones via 5-year zigzag pivots (≥30% swings). Major long-term levels.",
        date_col='SnR_Maj_Run_Date',
        sig_col_name='SnR_Maj_Signal'
    )

with row4[1]:
    # SnR Swing Card (1.5yr / 10%)
    snr_swg_df = pd.DataFrame()
    if not rec_data.empty and 'SnR_Swg_Signal' in rec_data.columns:
        raw_snr_swg = rec_data[rec_data['SnR_Swg_Signal'].isin(['BUY', 'SELL', 'WATCH'])].copy()
        if valid_tickers:
            raw_snr_swg['clean_ticker'] = raw_snr_swg['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            snr_swg_df = raw_snr_swg[raw_snr_swg['clean_ticker'].isin(valid_tickers)]
        else:
            snr_swg_df = raw_snr_swg if master_df.empty else pd.DataFrame()
    # Expand: one row per channel, CS = that channel's score
    snr_swg_df = expand_snr_all_signals(snr_swg_df, 'SnR_Swg')

    draw_strategy_card(
        "📐 SnR Swing (1.5yr / 10%)",
        snr_swg_df,
        snr_swing_hist_data,
        "snr_swing_strategy",
        columns=[
            'Ticker', 'SnR_Swg_Signal', 'Pct_From_52W_High', 'Pct_From_3Yr_High',
            'SnR_Swg_Support', 'SnR_Swg_Resistance',
            'SnR_Swg_Pct_From_Support', 'SnR_Swg_Pct_From_Resistance',
            'SnR_Swg_Channel_Gain_Pct', 'SnR_Swg_Score', 'SnR_Swg_CMP'
        ],
        help_text="Tactical S/R zones via 1.5-year zigzag pivots (≥10% swings). Short-term swing levels.",
        date_col='SnR_Swg_Run_Date',
        sig_col_name='SnR_Swg_Signal'
    )

with row4[2]:
    # SnR Short Card (1yr / 5%)
    snr_sht_df = pd.DataFrame()
    if not rec_data.empty and 'SnR_Sht_Signal' in rec_data.columns:
        raw_snr_sht = rec_data[rec_data['SnR_Sht_Signal'].isin(['BUY', 'SELL', 'WATCH'])].copy()
        if valid_tickers:
            raw_snr_sht['clean_ticker'] = raw_snr_sht['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            snr_sht_df = raw_snr_sht[raw_snr_sht['clean_ticker'].isin(valid_tickers)]
        else:
            snr_sht_df = raw_snr_sht if master_df.empty else pd.DataFrame()
    # Expand: one row per channel, CS = that channel's score
    snr_sht_df = expand_snr_all_signals(snr_sht_df, 'SnR_Sht')

    draw_strategy_card(
        "📐 SnR Short (1yr / 5%)",
        snr_sht_df,
        snr_short_hist_data,
        "snr_short_strategy",
        columns=[
            'Ticker', 'SnR_Sht_Signal', 'Pct_From_52W_High', 'Pct_From_3Yr_High',
            'SnR_Sht_Support', 'SnR_Sht_Resistance',
            'SnR_Sht_Pct_From_Support', 'SnR_Sht_Pct_From_Resistance',
            'SnR_Sht_Channel_Gain_Pct', 'SnR_Sht_Score', 'SnR_Sht_CMP'
        ],
        help_text="Short-term S/R zones via 1-year zigzag pivots (≥5% swings). High-frequency intraday/weekly levels.",
        date_col='SnR_Sht_Run_Date',
        sig_col_name='SnR_Sht_Signal'
    )

with row5[0]:
    # Bullish Engulfing Strategy Card
    be_buy_df = pd.DataFrame()
    if not rec_data.empty and 'BE_Signal' in rec_data.columns:
        raw_be = rec_data[rec_data['BE_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_be['clean_ticker'] = raw_be['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            be_buy_df = raw_be[raw_be['clean_ticker'].isin(valid_tickers)]
        else:
            be_buy_df = raw_be if master_df.empty else pd.DataFrame()

        if not be_buy_df.empty:
            be_buy_df['Buy Date'] = be_buy_df.get('BE_Buy_Date', '')
            be_buy_df['Sell Date'] = be_buy_df.get('BE_Sell_Date', '')

    draw_strategy_card(
        "🟡 Bullish Engulfing Strategy",
        be_buy_df,
        be_hist_data,
        "be_strategy",
        columns=[
            'Ticker', 'BE_Signal', 'BE_Buy_Price', 'BE_Target_Price', 'BE_Stop_Price',
            'Buy Date', 'BE_Sell_Price', 'Sell Date', 'BE_Exit_Type', 'BE_Pct_From_52W_High'
        ],
        help_text="On a Bullish Engulfing candle, if its High is broken the next day, we then watch (for up to 20 days) "
                   "for price to pull back to the candle's midpoint (High+Low)/2 = Buy Price. "
                   "Target = Buy + 2x(Buy - Low of that candle), Stop = Low of that candle — whichever is hit first closes the trade. "
                   "If the Buy Price isn't reached within 20 days, the signal is dropped.",
        date_col='BE_Last_Processed_Date',
        sig_col_name='BE_Signal'
    )

with row5[1]:
    # Bearish Engulfing Strategy Card
    br_sell_df = pd.DataFrame()
    if not rec_data.empty and 'BR_Signal' in rec_data.columns:
        raw_br = rec_data[rec_data['BR_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_br['clean_ticker'] = raw_br['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            br_sell_df = raw_br[raw_br['clean_ticker'].isin(valid_tickers)]
        else:
            br_sell_df = raw_br if master_df.empty else pd.DataFrame()

        if not br_sell_df.empty:
            br_sell_df['Buy Date'] = br_sell_df.get('BR_Buy_Date', '')

    draw_strategy_card(
        "🔴 Bearish Engulfing Strategy",
        br_sell_df,
        br_hist_data,
        "br_strategy",
        columns=[
            'Ticker', 'BR_Signal', 'BR_Buy_Price', 'BR_Target_Price', 'BR_Stop_Price',
            'Buy Date', 'BR_Pct_From_52W_High'
        ],
        help_text="On a Bearish Engulfing candle (Mother Candle), if its Low is broken we short at the Mother "
                   "Candle's Low — confirmation and entry can happen the same day. "
                   "Target = Entry - 3x(Stop - Entry), Stop = High of the Mother Candle — whichever is hit first closes the trade. "
                   "If the entry price isn't reached within 20 days, the signal is dropped.",
        date_col='BR_Last_Processed_Date',
        sig_col_name='BR_Signal'
    )

with row6[0]:
    # Doji Buy Strategy Card
    db_buy_df = pd.DataFrame()
    if not rec_data.empty and 'DB_Signal' in rec_data.columns:
        raw_db = rec_data[rec_data['DB_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_db['clean_ticker'] = raw_db['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            db_buy_df = raw_db[raw_db['clean_ticker'].isin(valid_tickers)]
        else:
            db_buy_df = raw_db if master_df.empty else pd.DataFrame()

        if not db_buy_df.empty:
            db_buy_df['Buy Date'] = db_buy_df.get('DB_Buy_Date', '')
            db_buy_df['Sell Date'] = db_buy_df.get('DB_Sell_Date', '')

    draw_strategy_card(
        "🟢 Doji Buy Strategy",
        db_buy_df,
        db_hist_data,
        "db_strategy",
        columns=[
            'Ticker', 'DB_Signal', 'DB_Buy_Price', 'DB_Target_Price', 'DB_Stop_Price',
            'Buy Date', 'DB_Sell_Price', 'Sell Date', 'DB_Exit_Type', 'DB_Pct_From_52W_High'
        ],
        help_text="On a long-leg Dragonfly Doji (long lower wick, little/no upper wick), we wait for a decisive CLOSE "
                   "above the doji's high (a fresh doji forming while we wait widens the zone). Once confirmed we watch "
                   "for price to pull back to the zone's midpoint = Buy Price. "
                   "Target = Buy + 2x(Buy - zone low), Stop = zone low — whichever is hit first closes the trade.",
        date_col='DB_Last_Processed_Date',
        sig_col_name='DB_Signal'
    )

with row6[1]:
    # Doji Short Strategy Card
    ds_sell_df = pd.DataFrame()
    if not rec_data.empty and 'DS_Signal' in rec_data.columns:
        raw_ds = rec_data[rec_data['DS_Signal'].isin(['BUY', 'SELL'])].copy()
        if valid_tickers:
            raw_ds['clean_ticker'] = raw_ds['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
            ds_sell_df = raw_ds[raw_ds['clean_ticker'].isin(valid_tickers)]
        else:
            ds_sell_df = raw_ds if master_df.empty else pd.DataFrame()

        if not ds_sell_df.empty:
            ds_sell_df['Buy Date'] = ds_sell_df.get('DS_Buy_Date', '')
            ds_sell_df['Sell Date'] = ds_sell_df.get('DS_Sell_Date', '')

    draw_strategy_card(
        "🟠 Doji Short Strategy",
        ds_sell_df,
        ds_hist_data,
        "ds_strategy",
        columns=[
            'Ticker', 'DS_Signal', 'DS_Buy_Price', 'DS_Target_Price', 'DS_Stop_Price',
            'Buy Date', 'DS_Sell_Price', 'Sell Date', 'DS_Exit_Type', 'DS_Pct_From_52W_High'
        ],
        help_text="On a long-leg Gravestone Doji (long upper wick, little/no lower wick), we wait for a decisive CLOSE "
                   "below the doji's low (a fresh doji forming while we wait widens the zone). Once confirmed we watch "
                   "for price to pull back to the zone's midpoint = Entry Price. "
                   "Target = Entry - 3x(zone high - Entry), Stop = zone high — whichever is hit first closes the trade.",
        date_col='DS_Last_Processed_Date',
        sig_col_name='DS_Signal'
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

