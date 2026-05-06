import pandas as pd
import numpy as np
import os
import trading_recommendations as tr

# Mock Streamlit to avoid errors
class MockSt:
    def error(self, x): print(f"ERROR: {x}")
    def info(self, x): print(f"INFO: {x}")
    def success(self, x): print(f"SUCCESS: {x}")
    def progress(self, x): pass
    def divider(self): pass

st = MockSt()

# Import notifier
import notifier

# Load data
REC_FILE = "cached_results/recommendations.csv"
rec_data = pd.read_csv(REC_FILE)
master_df = tr.get_all_scrips_data("Sheet3.1 5Apr")

# Pre-processing (from dashboard.py)
if not master_df.empty:
    master_df['scrip_clean'] = master_df['scrip'].astype(str).str.strip()
    # Mock Capitalization if missing or different
    # (Actually I should check what it is)
    print("Master Columns:", master_df.columns.tolist())
    if 'Capitalization' in master_df.columns:
        print("Cap values:", master_df['Capitalization'].unique())
    else:
        print("WARNING: Capitalization column not found in master_df")

def run_debug_reports(rec_data, master_df):
    start_date = pd.to_datetime("2024-01-01").date()
    end_date = pd.Timestamp.now().date()
    date_range = (start_date, end_date)

    strategies = [
        {"name": "Fantastic Strategy", "key": "fantastic", "signal_col": "Signal Type", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_Buy_From_CMP", "date_col": "Fantastic_Last_Processed_Date", "cols": ['Ticker', 'Pct_From_52W_High', 'Pct_Buy_From_CMP', 'Signal Type', 'Fantastic_Buy_Price', 'Buy Date']},
        {"name": "Envelope Strategy", "key": "env_strategy", "signal_col": "Envelope_Signal", "pct_52w": "Pct_From_52W_High", "pct_cmp": "Pct_Buy_From_CMP", "date_col": "Envelope_Last_Processed_Date", "cols": ['Ticker', 'Pct_From_52W_High', 'Pct_Buy_From_CMP', 'Envelope_Signal', 'Envelope_Buy_Price', 'Buy Date']},
    ]

    rec_with_meta = rec_data.copy()
    rec_with_meta['_clean_t'] = rec_with_meta['Ticker'].astype(str).str.replace("NSE:", "").replace("-EQ", "").str.strip()
    
    meta_cols = ["scrip_clean", "Capitalization", "Yearly All-Time High Sales (TTM)", "Yearly All-Time High Net Profit (TTM)"]
    meta_df = master_df[[c for c in meta_cols if c in master_df.columns]].copy()
    
    rec_full = rec_with_meta.merge(meta_df, left_on='_clean_t', right_on='scrip_clean', how='left')
    print(f"Total rows in joined data: {len(rec_full)}")

    caps = ["LC", "MC", "SC"]
    cap_thresholds = {"LC": -19, "MC": -29, "SC": -36}

    for strat in strategies:
        print(f"\n--- Strategy: {strat['name']} ---")
        s_col = strat['signal_col']
        if s_col not in rec_full.columns:
            # Fallback for Fantastic/HL
            if s_col == "Signal Type":
                # Look for Fantastic_Signal or HighLow_Signal
                if strat['key'] == "fantastic" and "Fantastic_Signal" in rec_full.columns:
                    s_col = "Fantastic_Signal"
                elif strat['key'] == "hl_strategy" and "HighLow_Signal" in rec_full.columns:
                    s_col = "HighLow_Signal"
            
        if s_col not in rec_full.columns:
            print(f"Signal column {s_col} not found")
            continue
            
        df_strat_base = rec_full[rec_full[s_col].astype(str).str.strip().str.upper().isin(["BUY", "SELL", "LOW LINE BUY", "MID LINE BUY"])].copy()
        print(f"Rows with signals ({s_col}): {len(df_strat_base)}")
        
        if df_strat_base.empty: continue

        # Check a few rows
        for cap in caps:
            for prof_val in ["TRUE", "FALSE"]:
                df_strat = df_strat_base.copy()
                
                # Cap filter
                df_strat = df_strat[df_strat['Capitalization'].astype(str).str.strip().str.upper() == cap]
                if df_strat.empty: continue
                print(f"  [{cap}] Cap filtered rows: {len(df_strat)}")
                
                # Sales filter
                if "Yearly All-Time High Sales (TTM)" in df_strat.columns:
                    df_strat = df_strat[df_strat["Yearly All-Time High Sales (TTM)"].astype(str).str.strip().str.upper() == "TRUE"]
                    print(f"  [{cap}] Sales TRUE filtered: {len(df_strat)}")
                
                # Profit filter
                if "Yearly All-Time High Net Profit (TTM)" in df_strat.columns:
                    df_strat = df_strat[df_strat["Yearly All-Time High Net Profit (TTM)"].astype(str).str.strip().str.upper() == prof_val]
                    print(f"  [{cap}] Profit {prof_val} filtered: {len(df_strat)}")

                if df_strat.empty: continue
                
                # Thresholds
                p52_col = strat['pct_52w']
                thresh = cap_thresholds[cap]
                if p52_col in df_strat.columns:
                    df_strat = df_strat[df_strat[p52_col].apply(notifier.clean_for_filt) <= thresh]
                    print(f"  [{cap}] Pct52W <= {thresh} filtered: {len(df_strat)}")

                pcmp_col = strat['pct_cmp']
                if pcmp_col in df_strat.columns:
                    df_strat = df_strat[df_strat[pcmp_col].apply(notifier.clean_for_filt) <= 5]
                    print(f"  [{cap}] PctCMP <= 5 filtered: {len(df_strat)}")

run_debug_reports(rec_data, master_df)
