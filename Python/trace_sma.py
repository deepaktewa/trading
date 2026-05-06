import sys
import os
import pandas as pd

# Add the directory containing the modules to the path
sys.path.append('/Users/tewani/codebase/trading/Python')

import trading_recommendations as tr

def trace_sma_sell():
    ticker = "NSE:RELIANCE-EQ"
    print(f"Tracing SMA Strategy for {ticker}...")
    
    # Enable verbose
    tr.SMA_Strategy(ticker, verbose=True, force_refresh=True)
    
    # Check history again
    HIST_FILE = "cached_results/sma_strategy_history.csv"
    if os.path.exists(HIST_FILE):
        df_hist = pd.read_csv(HIST_FILE)
        ticker_hist = df_hist[df_hist['ticker'] == ticker]
        print("\nHistory for Ticker after run:")
        print(ticker_hist)
    else:
        print("\nsma_strategy_history.csv NOT FOUND")

if __name__ == "__main__":
    trace_sma_sell()
