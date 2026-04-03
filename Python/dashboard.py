import streamlit as st
import pandas as pd
import trading_recommendations as tr
import os
import time

st.set_page_config(page_title="Fantastic Indicator Dashboard", layout="wide")

st.title("Fantastic Indicator Dashboard")

# --- Constants ---
CACHE_DIR = "cached_results"
REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
HIST_FILE = os.path.join(CACHE_DIR, "fantastic_indicator_history.csv")
HL_HIST_FILE = os.path.join(CACHE_DIR, "52WkHL_history.csv")
ENV_HIST_FILE = os.path.join(CACHE_DIR, "envelope_history.csv")

# --- Sidebar ---
st.sidebar.header("Controls")
force_scan = st.sidebar.checkbox("Force Scan (Full Update)", value=False, help="If checked, skips caching and re-fetches everything from Angel One.")

if st.sidebar.button("Refresh All Strategies"):
    scrips = tr.read_scrips_from_sheet("Sheet3.1")
    if scrips:
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         total = len(formatted_tickers)
         
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Scanning {ticker} ({i+1}/{total})")
             try:
                 # Run all strategies sequentially
                 tr.Fantastic_Indicator(ticker, verbose=False, force_refresh=force_scan)
                 tr.HighLow_Strategy(ticker, verbose=False, force_refresh=force_scan)
                 tr.Envelope_Strategy(ticker, verbose=False, force_refresh=force_scan)
             except Exception as e:
                 print(f"Error {ticker}: {e}")
             prog_bar.progress((i+1)/total)
             
         status_txt.text("Complete")
         st.success("All Strategies Updated")
         time.sleep(1)
         st.rerun()

if st.sidebar.button("Refresh Fantastic Data"):
    with st.spinner("Scanning Market (Fantastic)..."):
        scrips = tr.read_scrips_from_sheet("Sheet3.1")
        if scrips:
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
        scrips = tr.read_scrips_from_sheet("Sheet3.1")
        if scrips:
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
    scrips = tr.read_scrips_from_sheet("Sheet3.1")
    if scrips:
         # Format tickers
         formatted_tickers = [t if ':' in t else f"NSE:{t}-EQ" for t in scrips]
         
         # UI Elements
         prog_bar = st.sidebar.progress(0)
         status_txt = st.sidebar.empty()
         
         # Run Sequential
         for i, ticker in enumerate(formatted_tickers):
             status_txt.text(f"Scanning {ticker} ({i+1}/{len(formatted_tickers)})")
             try:
                 tr.Envelope_Strategy(ticker, verbose=False, force_refresh=force_scan) # Implicitly save_to_file=True
             except Exception as e:
                 print(f"Error scanning {ticker}: {e}")
             
             prog_bar.progress((i+1)/len(formatted_tickers))
             
         status_txt.text("Saving results...")
             
         st.success("Envelope Scan Complete")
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
            
            def format_df(d_in):
                d = d_in.copy()
                cols_to_fmt = ['Allowed Investment', 'Current Increase in Value', 'Total Investment', 'Current Value', 'Buy Price', 'CMP']
                for c in cols_to_fmt:
                    if c in d.columns:
                        d[c] = d[c].apply(lambda x: f"{x:,.2f}" if pd.notna(x) and isinstance(x, (int, float)) else str(x) if pd.notna(x) else "")
                return d

            def get_threshold(mcap, mult):
                mcap = str(mcap).strip().upper()
                if mcap not in ["LC", "MC", "SC"]: mcap = "MC"
                return (-10.0 * mult) if mcap == "LC" else ((-19.0 * mult) if mcap == "SC" else (-14.0 * mult))

            b_thresh = best_df['Market Cap'].apply(lambda x: get_threshold(x, 1))
            c_thresh = best_df['Market Cap'].apply(lambda x: get_threshold(x, 2))
            d_thresh = best_df['Market Cap'].apply(lambda x: get_threshold(x, 3))
            
            inc = best_df['_Increase_Num']
            
            df_all = format_df(res_df)
            df_b = format_df(res_df[inc < b_thresh])
            df_c = format_df(res_df[inc < c_thresh])
            df_d = format_df(res_df[inc < d_thresh])
            
            df_rebuy = pd.DataFrame()
            if not df_closed.empty and 'CMP' in df_closed.columns and 'Buy Price' in df_closed.columns:
                df_closed['_CMP_Num'] = df_closed['CMP'].apply(clean_num)
                df_closed['_Buy_Price_Num'] = df_closed['Buy Price'].apply(clean_num)
                mask_rebuy = (df_closed['_CMP_Num'] > 0) & (df_closed['_Buy_Price_Num'] > 0) & (df_closed['_CMP_Num'] <= df_closed['_Buy_Price_Num'])
                df_rebuy = df_closed[mask_rebuy].copy()
                df_rebuy = df_rebuy.drop(columns=['_Profit_Num', '_CMP_Num', '_Buy_Price_Num'], errors='ignore')
            
            # --- Sleek Tab Layout ---
            t1, t2, t3, t4, t5 = st.tabs([
                "All Open Positions", 
                f"B Trades ({len(df_b)})", 
                f"C Trades ({len(df_c)})", 
                f"D Trades ({len(df_d)})",
                f"Rebuy ({len(df_rebuy)})"
            ])
            
            with t1:
                st.dataframe(df_all, hide_index=True, use_container_width=True, height=400)
            with t2:
                if not df_b.empty: st.dataframe(df_b, hide_index=True, use_container_width=True, height=400)
                else: st.info("No stocks qualify for B trades category.")
            with t3:
                if not df_c.empty: st.dataframe(df_c, hide_index=True, use_container_width=True, height=400)
                else: st.info("No stocks qualify for C trades category.")
            with t4:
                if not df_d.empty: st.dataframe(df_d, hide_index=True, use_container_width=True, height=400)
                else: st.info("No stocks qualify for D trades category.")
            with t5:
                if not df_rebuy.empty: st.dataframe(df_rebuy, hide_index=True, use_container_width=True, height=400)
                else: st.info("No stocks qualify for Rebuy category.")


        except Exception as e:
            st.error(f"Failed to fetch or process data: {e}")

if st.sidebar.button("Check current status of stocks"):
    show_open_positions()

# --- Helper: Load Data ---
@st.cache_data(ttl=3600)
def load_master_data():
    return tr.get_all_scrips_data("Sheet3.1")

def load_local_data():
    rec_df = pd.DataFrame()
    hist_df = pd.DataFrame()
    hl_hist_df = pd.DataFrame()
    env_hist_df = pd.DataFrame()
    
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
        
    return rec_df, hist_df, hl_hist_df, env_hist_df

master_df = load_master_data()
master_df = load_master_data()
rec_data, hist_data, hl_hist_data, env_hist_data = load_local_data()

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

# --- Section: Filters ---
with st.expander("Fundamental Filters", expanded=True):
    st.caption("Filter stocks based on fundamental metrics from Sheet.")
    
    # Filter configuration
    # Boolean columns found in sheet
    boolean_cols = [
        "SMA BUY Signal", "SMA SELL Signal", 
        "Envelope Buy Signal", "Envelope Sell Signal", 
        "BB Buy Signal", "BB Sell Signal", 
        "52WkHighLow Buy Signal", "52WkHighLow Sell Signal",
        "Buy ?"
    ]
    
    filter_cols = [
        "Quarter All-Time High Sales (TTM)", "Quarter All-Time High Net Profit (TTM)", 
        "ROCE %", "ROE %", "Debt / Eq", "Public Hold %", "Net Profit Last Year",
        "Capitalization"
    ] + boolean_cols
    
    # Identify available columns from the list
    available_filters = [c for c in filter_cols if c in master_df.columns]
    
    active_filters = {}
    
    cols = st.columns(3)
    simple_bools = ["Quarter All-Time High Sales (TTM)", "Quarter All-Time High Net Profit (TTM)"]
    
    for i, col_name in enumerate(available_filters):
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
    if not filtered_master.empty:
        for col, (op, val) in active_filters.items():
            # Conversion logic
            if col not in boolean_cols and col != "Capitalization" and col not in simple_bools:
                if filtered_master[col].dtype == object:
                     clean_col = filtered_master[col].astype(str).str.replace("%", "").str.replace(",", "")
                     filtered_master[col] = pd.to_numeric(clean_col, errors='coerce')
            
            if op == "IN":
                filtered_master = filtered_master[filtered_master[col].isin(val)]
            elif op == ">=":
                filtered_master = filtered_master[filtered_master[col] >= val]
            elif op == "<=":
                filtered_master = filtered_master[filtered_master[col] <= val]
            elif op == "==":
                if col in boolean_cols:
                    # Case insensitive string comparison
                    filtered_master = filtered_master[filtered_master[col].astype(str).str.upper() == str(val).upper()]
                else:
                    filtered_master = filtered_master[filtered_master[col] == val]
                
        st.write(f"Stocks matching criteria: {len(filtered_master)}")

    # Update valid tickers based on filters
    if 'scrip_clean' in filtered_master.columns:
        valid_tickers = filtered_master['scrip_clean'].tolist()

# --- Section: Top Grid (Selected Stock Details) ---
st.subheader("Stock Details")
selected_ticker_state = st.session_state.get('global_selected_ticker', None)

if selected_ticker_state:
    # Find in Master DF
    clean_ticker = str(selected_ticker_state).replace("NSE:", "").replace("-EQ", "").strip()
    
    row = pd.DataFrame()
    if not master_df.empty and 'scrip_clean' in master_df.columns:
        row = master_df[master_df['scrip_clean'] == clean_ticker]
    
    if not row.empty:
        # Columns D(3) to AA(26) + AX(49)
        max_col = len(row.columns)
        indices = list(range(3, min(27, max_col))) 
        if 49 < max_col:
            indices.append(49)
            
        display_df = row.iloc[:, indices]
        
        # Beautiful Grid Display
        with st.container(border=True):
            st.markdown(f"### {clean_ticker} Details")
            metrics = display_df.columns.tolist()
            cols = st.columns(4)
            val_row = display_df.iloc[0]
            
            for i, metric in enumerate(metrics):
                val = val_row[metric]
                disp_val = str(val)
                # Simple formatting attempt
                try:
                     clean_val = str(val).replace(",", "").replace("%", "")
                     if clean_val.replace(".", "", 1).isdigit():
                         f_val = float(clean_val)
                         disp_val = f"{f_val:,.2f}"
                except: pass
                
                cols[i % 4].metric(label=metric, value=disp_val)
    else:
        st.info(f"No details found in Sheet for {clean_ticker}")
else:
    st.empty()


# --- Helper: History Popup ---
@st.dialog("Stock History")
def show_history_dialog(ticker, ticker_hist_df):
    st.caption(f"Historical Performance for {ticker}")
    if not ticker_hist_df.empty:
        # Format columns
        display_cols = ['Date of Buy', 'Date of Sell', 'Total Days', '% from 52W High', 'Buy Price', 'Sell Price', 
                        'Low Found Date', 'High Found Date', 'Low Found Price', 'High Found Price', 
                        'Buy Date', 'Sell Date', 'Signal Type', 'Gain %', 'Days Held']
        # Filter cols that exist
        cols = [c for c in display_cols if c in ticker_hist_df.columns]
        st.dataframe(ticker_hist_df[cols], use_container_width=True)
    else:
        st.info("No historical trades recorded.")

# --- Main Section: Recommendations ---
# --- Helper: Strategy Card ---
def draw_strategy_card(title, data, history_df, key_prefix, columns=None, help_text=""):
    """
    Draws a compact card for a strategy.
    """
    with st.container(border=True):
        st.subheader(title, help=help_text)
        
        selected_ticker = None
        
        if not data.empty:
            # Display compact table
            if columns:
                cols_to_show = [c for c in columns if c in data.columns]
            else:
                cols_to_show = ['Ticker', 'Current_Price', 'Last_Processed_Date']
                cols_to_show = [c for c in cols_to_show if c in data.columns]
            
            # Clickable Dataframe
            # Note: on_select requires Streamlit 1.35+
            event = st.dataframe(
                data[cols_to_show], 
                use_container_width=True, 
                height=250, 
                hide_index=True,
                on_select="rerun",
                selection_mode="single-row",
                key=f"{key_prefix}_df"
            )
            
            # Handle Selection from Table
            if len(event.selection.rows) > 0:
                row_idx = event.selection.rows[0]
                selected_ticker = data.iloc[row_idx]['Ticker']
                st.session_state.global_selected_ticker = selected_ticker
            
            # Action Bar
            c1, c2 = st.columns([2, 1])
            with c1:
                tickers_list = data['Ticker'].unique().tolist()
                
                # Update global from dropdown
                def update_global():
                     st.session_state.global_selected_ticker = st.session_state[f"{key_prefix}_select"]
                
                # Determine index for selectbox
                idx = 0
                current_global = st.session_state.get('global_selected_ticker')
                
                # If table just set the global, we want dropdown to match
                if current_global in tickers_list:
                    idx = tickers_list.index(current_global)
                    selected_ticker = current_global
                
                sel_box = st.selectbox(
                    "Select Ticker for History", 
                    options=tickers_list, 
                    index=idx,
                    key=f"{key_prefix}_select",
                    label_visibility="collapsed",
                    on_change=update_global
                )
                
                if not selected_ticker:
                    selected_ticker = sel_box

            with c2:
                if st.button("Chk Hist", key=f"{key_prefix}_btn", help="Check Historical Performance"):
                    if selected_ticker and not history_df.empty:
                        ticker_hist = history_df[history_df['Ticker'] == selected_ticker]
                        show_history_dialog(selected_ticker, ticker_hist)
                    else:
                        st.info("No history available.")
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
    """)

# --- Main Layout ---
col1, col2, col3 = st.columns(3)

with col1:
    # Fantastic Indicator Card
    fantastic_buy_df = pd.DataFrame()
    if not rec_data.empty:
        col_name = 'Fantastic_Signal'
        if col_name in rec_data.columns:
            raw_buy = rec_data[rec_data[col_name] == 'BUY'].copy()
            
            # Filter by Fundamental Filters (valid_tickers)
            if valid_tickers:
                 # Check if Ticker matches valid_tickers (handling NSE: prefix)
                 # Ticker format: NSE:SBIN-EQ or SBIN
                 # valid_tickers format: usually SBIN
                 
                 # Vectorized check
                 raw_buy['clean_ticker'] = raw_buy['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
                 fantastic_buy_df = raw_buy[raw_buy['clean_ticker'].isin(valid_tickers)]
            else:
                 # If valid_tickers is empty (failed to load sheet?), show all OR show none?
                 # If sheet failed, master_df is empty. valid_tickers empty. 
                 # But we can fallback to show all if filters are not active?
                 # But logic above sets valid_tickers = [] if master empty.
                 # Let's show all if master_df is empty, but filter if master_df loaded.
                 if master_df.empty:
                     fantastic_buy_df = raw_buy
                 else:
                     fantastic_buy_df = pd.DataFrame() # Filtered everything out or empty selection
    
    draw_strategy_card("Fantastic Strategy", fantastic_buy_df, hist_data, "fantastic", 
                       columns=['Ticker', 'Pct_From_52W_High', 'Fantastic_Signal', 'Fantastic_Buy_Price', 'Fantastic_Last_Processed_Date', 'Fantastic_Run_Date'],
                       help_text="Oversold bounce strategy using MAs, Stochastics, and 52-week high distance.")

with col2:
    # 52 Week High Low Strategy Card
    hl_buy_df = pd.DataFrame()
    if not rec_data.empty:
        col_name = 'HighLow_Signal'
        if col_name in rec_data.columns:
            # Show BUY or SELL recommendations
            raw_hl = rec_data[rec_data[col_name].isin(['BUY', 'SELL'])].copy()
            
            # Filter by Fundamental Filters
            if valid_tickers:
                 raw_hl['clean_ticker'] = raw_hl['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
                 hl_buy_df = raw_hl[raw_hl['clean_ticker'].isin(valid_tickers)]
            else:
                 if master_df.empty:
                     hl_buy_df = raw_hl
                 else:
                     hl_buy_df = pd.DataFrame()
    
    draw_strategy_card("52 Week High Low", hl_buy_df, hl_hist_data, "hl_strategy",
                       columns=['Ticker', 'Pct_From_52W_High', 'HighLow_Signal', 'HighLow_Buy_Price', 'HighLow_Sell_Price', 'HighLow_Last_Processed_Date', 'HighLow_Run_Date'],
                       help_text="Long-term mean reversion buying 18-month lows and selling 18-month highs.")

with col3:
    # Envelope Strategy Card
    env_buy_df = pd.DataFrame()
    if not rec_data.empty:
        col_name = 'Envelope_Signal'
        if col_name in rec_data.columns:
            # Show Buy Signals (Low Line Buy / Mid Line Buy)
            raw_env = rec_data[rec_data[col_name].astype(str).str.contains("Buy", case=False, na=False)].copy()
            
            if valid_tickers:
                 raw_env['clean_ticker'] = raw_env['Ticker'].astype(str).str.replace("NSE:", "").str.replace("-EQ", "").str.strip()
                 env_buy_df = raw_env[raw_env['clean_ticker'].isin(valid_tickers)]
            else:
                 if master_df.empty:
                     env_buy_df = raw_env
                 else:
                     env_buy_df = pd.DataFrame()
    
    draw_strategy_card("Envelope Strategy", env_buy_df, env_hist_data, "env_strategy",
                       columns=['Ticker', 'Pct_From_52W_High', 'Envelope_Signal', 'Envelope_Buy_Price', 'Envelope_Sell_Price', 'Envelope_Last_Processed_Date', 'Envelope_Run_Date'],
                       help_text="Mean reversion strategy using a 13% envelope around the 200-day SMA.")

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

