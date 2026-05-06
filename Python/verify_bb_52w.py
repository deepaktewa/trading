import sys
import os
import pandas as pd

# Add current dir to path
sys.path.append(os.getcwd())

import trading_recommendations as tr

# Run for a sample ticker
ticker = "NSE:RELIANCE-EQ"
print(f"\n--- Running BB Strategy for {ticker} ---")
tr.BB_Strategy(ticker, verbose=True)

# Read recommendations.csv to verify
REC_FILE = "cached_results/recommendations.csv"
if os.path.exists(REC_FILE):
    df = pd.read_csv(REC_FILE)
    if 'BB_Pct_from_52W_High' in df.columns:
        bb_df = df[df['Ticker'] == ticker][['Ticker', 'BB_Signal', 'BB_Pct_from_52W_High']]
        print("\nRecommendations for BB Strategy (52W High):")
        print(bb_df)
    else:
        print("\nColumn BB_Pct_from_52W_High NOT found in recommendations.csv")
else:
    print("\nrecommendations.csv not found!")
