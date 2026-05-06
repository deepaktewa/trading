import sys
import os
import pandas as pd
import pandas_ta as ta

# Add the directory containing the modules to the path
sys.path.append('/Users/tewani/codebase/trading/Python')

import trading_recommendations as tr

def check_reliance_sell():
    ticker = "NSE:RELIANCE-EQ"
    df = tr.stockname(ticker, 1440, 2000)
    if df is None:
         print("No data for RELIANCE")
         return
    
    df.columns = [c.lower() for c in df.columns]
    df['sma20'] = ta.sma(df['close'], length=20)
    df['sma50'] = ta.sma(df['close'], length=50)
    df['sma200'] = ta.sma(df['close'], length=200)
    
    df['buy_signal'] = (df['close'] < df['sma20']) & (df['sma20'] < df['sma50']) & (df['sma50'] < df['sma200'])
    df['sell_signal'] = (df['close'] > df['sma20']) & (df['sma20'] > df['sma50']) & (df['sma50'] > df['sma200'])
    
    # Filter after 2024-10-21 (RELIANCE Buy Date in history)
    recent = df[df.index >= '2024-10-21']
    
    print(f"Checking RELIANCE from 2024-10-21. Total days: {len(recent)}")
    sells = recent[recent['sell_signal']]
    if not sells.empty:
        print(f"Found {len(sells)} SELL signals!")
        print(sells[['close', 'sma20', 'sma50', 'sma200']].tail())
    else:
        print("NO SELL signals found for RELIANCE since 2024-10-21.")
        # Check last state
        last = recent.iloc[-1]
        print(f"Current State: Close={last['close']}, SMA20={last['sma20']}, SMA50={last['sma50']}, SMA200={last['sma200']}")
        print(f"Condition Close > SMA20 > SMA50 > SMA200: {last['close'] > last['sma20']} > {last['sma20'] > last['sma50']} > {last['sma50'] > last['sma200']}")

if __name__ == "__main__":
    check_reliance_sell()
