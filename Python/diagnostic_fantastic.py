import pandas as pd
import numpy as np
import os
import trading_recommendations as tr
import notifier

# Load data
REC_FILE = "cached_results/recommendations.csv"
rec_data = pd.read_csv(REC_FILE)
master_df = tr.get_all_scrips_data("Sheet3.1 5Apr")

# Pre-processing (Same as dashboard.py)
master_df['scrip_clean'] = master_df['scrip'].astype(str).str.strip()
col_b_name = master_df.columns[1]
def get_cap_category(val):
    try:
        v = float(val)
        if v < 110: return "LC"
        elif 110 <= v <= 261: return "MC"
        else: return "SC"
    except: return "Unknown"
master_df['Capitalization'] = master_df[col_b_name].apply(get_cap_category)

rec_with_meta = rec_data.copy()
rec_with_meta['_clean_t'] = rec_with_meta['Ticker'].astype(str).str.replace("NSE:", "", regex=False).replace("-EQ", "", regex=False).str.strip()

meta_df = master_df.copy()
meta_df['_clean_m'] = meta_df['scrip'].astype(str).str.replace("NSE:", "", regex=False).replace("-EQ", "", regex=False).str.strip()

rec_full = rec_with_meta.merge(meta_df, left_on='_clean_t', right_on='clean_m' if 'clean_m' in meta_df.columns else '_clean_m', how='left')

print(f"Total merged rows: {len(rec_full)}")

# Step 1: Strategy Signal
df = rec_full[rec_full['Fantastic_Signal'].astype(str).str.strip().str.upper().isin(["BUY", "SELL"])].copy()
print(f"Fantastic Signal exists (BUY/SELL): {len(df)} rows")
if not df.empty:
    print("Signals found:", df[['Ticker', 'Fantastic_Signal']].values[:5])

# Step 2: Date Filter (2024-01-01)
start_date = pd.to_datetime("2024-01-01").date()
def parse_date(x):
    try: return pd.to_datetime(x, errors='coerce').date()
    except: return None
df['_buy_date_clean'] = df['Fantastic_Buy_Date'].apply(parse_date)
df = df[df['_buy_date_clean'] >= start_date]
print(f"Date >= 2024-01-01: {len(df)} rows")

# Step 3: Capitalization LC
df_lc = df[df['Capitalization'] == "LC"]
print(f"Capitalization LC: {len(df_lc)} rows")
if not df_lc.empty:
    print("LC Tickers:", df_lc['Ticker'].tolist())

# Step 4: Fundamentals
if "Yearly All-Time High Sales (TTM)" in df_lc.columns:
    df_sales = df_lc[df_lc["Yearly All-Time High Sales (TTM)"].astype(str).str.strip().str.upper() == "TRUE"]
    print(f"Sales TRUE: {len(df_sales)} rows")
    if not df_sales.empty:
        if "Yearly All-Time High Net Profit (TTM)" in df_sales.columns:
            df_prof = df_sales[df_sales["Yearly All-Time High Net Profit (TTM)"].astype(str).str.strip().str.upper() == "TRUE"]
            print(f"Profit TRUE: {len(df_prof)} rows")
            
            # Step 5: Thresholds
            if not df_prof.empty:
                df_thresh = df_prof[df_prof['Pct_From_52W_High'].apply(notifier.clean_for_filt) <= -19]
                print(f"Correction <= -19%: {len(df_thresh)} rows")
                if not df_thresh.empty:
                    df_final = df_thresh[df_thresh['Pct_Buy_From_CMP'].apply(notifier.clean_for_filt) <= 5]
                    print(f"Rally <= 5%: {len(df_final)} rows")
                    if not df_final.empty:
                        print("FINAL MATCHES:", df_final[['Ticker', 'Pct_From_52W_High', 'Pct_Buy_From_CMP']].values)
                    else:
                        print("REASON: No matches after Pct_Buy_From_CMP filter")
                else:
                    print("REASON: No matches after Pct_From_52W_High filter")
        else:
            print("REASON: Profit column missing")
    else:
        print("REASON: Sales TRUE filter failed")
else:
    print("REASON: Sales column missing")
