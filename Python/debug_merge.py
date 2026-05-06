import pandas as pd
import numpy as np
import os
import trading_recommendations as tr

# Load data
REC_FILE = "cached_results/recommendations.csv"
rec_data = pd.read_csv(REC_FILE)
master_df = tr.get_all_scrips_data("Sheet3.1 5Apr")

# Pre-processing (from dashboard.py)
if not master_df.empty:
    master_df['scrip_clean'] = master_df['scrip'].astype(str).str.strip()
    
    # Calculate Capitalization (from dashboard.py line 875)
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
rec_with_meta['_clean_t'] = rec_with_meta['Ticker'].astype(str).str.replace("NSE:", "").replace("-EQ", "").str.strip()

meta_cols = ["scrip_clean", "Capitalization", "Yearly All-Time High Sales (TTM)", "Yearly All-Time High Net Profit (TTM)"]
meta_df = master_df[[c for c in meta_cols if c in master_df.columns]].copy()

rec_full = rec_with_meta.merge(meta_df, left_on='_clean_t', right_on='scrip_clean', how='left')

print("Columns in rec_full:", rec_full.columns.tolist())
print("\nSample Rows (First 5):")
cols_to_print = ["Ticker", "Capitalization", "Yearly All-Time High Sales (TTM)", "Yearly All-Time High Net Profit (TTM)", "Fantastic_Signal", "Envelope_Signal"]
cols_to_print = [c for c in cols_to_print if c in rec_full.columns]
print(rec_full[cols_to_print].head(10))

print("\nValue Counts for Capitalization:")
print(rec_full['Capitalization'].value_counts())

print("\nValue Counts for Sales TTM:")
if "Yearly All-Time High Sales (TTM)" in rec_full.columns:
    print(rec_full['Yearly All-Time High Sales (TTM)'].value_counts())
else:
    print("Yearly All-Time High Sales (TTM) NOT FOUND")

print("\nValue Counts for Net Profit TTM:")
if "Yearly All-Time High Net Profit (TTM)" in rec_full.columns:
    print(rec_full['Yearly All-Time High Net Profit (TTM)'].value_counts())
else:
    print("Yearly All-Time High Net Profit (TTM) NOT FOUND")
