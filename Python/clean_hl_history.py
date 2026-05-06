import pandas as pd
import os

HL_HIST_FILE = '/Users/tewani/codebase/trading/Python/cached_results/52WkHL_history.csv'

if os.path.exists(HL_HIST_FILE):
    df = pd.read_csv(HL_HIST_FILE)
    initial_len = len(df)
    
    # 1. Drop rows with clearly corrupted dates (Negative Days Held)
    df['Low Found Date'] = pd.to_datetime(df['Low Found Date'], errors='coerce')
    df['High Found Date'] = pd.to_datetime(df['High Found Date'], errors='coerce')
    
    # Identify corruption: High Found Date is not null and is before or same as Low Found Date
    mask_corrupt = df['High Found Date'].notna() & (df['High Found Date'] <= df['Low Found Date'])
    print(f"Removing {mask_corrupt.sum()} corrupted rows (High <= Low).")
    df = df[~mask_corrupt]
    
    # 2. Drop "Noise" trades (very short duration in the early simulation period)
    # This addresses the 212-220 "Daily Buy/Sell" issue for ICICI and others
    # Any trade with < 5 days held that started in the first 6 months of the data fetch
    early_cutoff = pd.Timestamp('2021-06-01') # Approx 6 months into the known start
    mask_noise = (df['Days Held'] < 5) & (df['Low Found Date'] < early_cutoff)
    print(f"Removing {mask_noise.sum()} early noise trades (Days Held < 5 and Date < 2021-06-01).")
    df = df[~mask_noise]
    
    # 3. Handle specific ticker ICICIBANK cleanup if any junk remains
    # (The generic rules above should catch it, but let's be thorough)
    
    print(f"Final Count: {len(df)} (Removed {initial_len - len(df)} rows)")
    
    # Save back
    df.to_csv(HL_HIST_FILE, index=False)
    print("Cleanup complete.")
else:
    print("History file not found.")
