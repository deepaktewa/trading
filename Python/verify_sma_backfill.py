import sys
import os
import pandas as pd

# Add the directory containing the modules to the path
sys.path.append('/Users/tewani/codebase/trading/Python')

import trading_recommendations as tr

def refresh_sample_tickers():
    tickers = ["NSE:HDFCBANK-EQ", "NSE:TCS-EQ", "NSE:INFY-EQ"]
    print(f"Refreshing SMA Strategy for {tickers}...")
    
    for ticker in tickers:
        print(f"\nProcessing {ticker}...")
        tr.SMA_Strategy(ticker, verbose=True, force_refresh=True)
    
    # Check history summary
    HIST_FILE = "cached_results/sma_strategy_history.csv"
    if os.path.exists(HIST_FILE):
        df_hist = pd.read_csv(HIST_FILE)
        counts = df_hist['ticker'].value_counts()
        print("\nHistory Counts per Ticker:")
        print(counts[counts.index.isin(tickers)])
        
        # Show sample rows for one
        print(f"\nSample rows for {tickers[0]}:")
        print(df_hist[df_hist['ticker'] == tickers[0]])
    else:
        print("\nsma_strategy_history.csv NOT FOUND")

if __name__ == "__main__":
    refresh_sample_tickers()
