import os
import pandas as pd
import numpy as np
from datetime import datetime
from trading_recommendations import stockname, csv_lock

CACHE_DIR = "cached_results"

# Map of history files and their column names for [Ticker, Buy Date, Buy Price]
HISTORY_FILES = {
    "fantastic_indicator_history.csv": ["Ticker", "Date of Buy", "Buy Price"],
    "52WkHL_history.csv": ["Ticker", "Low Found Date", "Low Found Price"],
    "envelope_history.csv": ["Ticker", "Buy Date", "Buy Price"],
    "super_strategy_history.csv": ["Ticker", "Buy_Date", "Buy_Price"],
    "rsi_20_history.csv": ["Ticker", "Buy_Date", "Buy_Price"],
    "bb_strategy_history.csv": ["Ticker", "Buy_Date", "Buy_Price"],
    "knoxville_history.csv": ["Ticker", "Buy_Date", "Buy_Price"],
    "sma_strategy_history.csv": ["Ticker", "Buy Date", "Buy Price"]
}

def backfill_file(filename, ticker_col, date_col, price_col):
    filepath = os.path.join(CACHE_DIR, filename)
    if not os.path.exists(filepath):
        print(f"File not found: {filename}")
        return

    print(f"Processing {filename}...")
    
    with csv_lock:
        df_hist = pd.read_csv(filepath)
    
    if df_hist.empty:
        print(f"Empty file: {filename}")
        return

    # Ensure date column is datetime
    df_hist[date_col] = pd.to_datetime(df_hist[date_col], format='mixed', errors='coerce')
    
    # Track unique tickers to fetch data once
    tickers = df_hist[ticker_col].unique()
    
    updated_rows = []
    
    for ticker in tickers:
        print(f"  Fetching data for {ticker}...")
        df_ohlc = stockname(ticker, 1440, 2000, allow_fetch=False)
        if df_ohlc is None or df_ohlc.empty:
            print(f"    No data found for {ticker}")
            continue
            
        df_ohlc.columns = [c.lower() for c in df_ohlc.columns]
        df_ohlc.sort_index(inplace=True)
        
        # Pre-calculate 18M, 3Y highs and 200 DMA
        df_ohlc['18m_high'] = df_ohlc['high'].rolling(window=378, min_periods=1).max()
        df_ohlc['3yr_high'] = df_ohlc['high'].rolling(window=756, min_periods=1).max()
        df_ohlc['200_dma']  = df_ohlc['close'].rolling(window=200, min_periods=1).mean()
        
        ticker_mask = df_hist[ticker_col] == ticker
        ticker_trades = df_hist[ticker_mask]
        
        for idx, row in ticker_trades.iterrows():
            buy_date = row[date_col]
            buy_price = row[price_col]
            
            if pd.isna(buy_date) or pd.isna(buy_price):
                continue
                
            # Find the context for this buy date
            try:
                # Get the record for this date
                if buy_date in df_ohlc.index:
                    ctx_row = df_ohlc.loc[buy_date]
                else:
                    # Find last available date before or equal to buy_date
                    past_data = df_ohlc[df_ohlc.index <= buy_date]
                    if past_data.empty:
                        continue
                    ctx_row = past_data.iloc[-1]
                
                h18 = ctx_row['18m_high']
                h3y = ctx_row['3yr_high']
                dma = ctx_row['200_dma']
                
                pct_18m = round(((float(buy_price) - h18) / h18) * 100, 2)
                pct_3y = round(((float(buy_price) - h3y) / h3y) * 100, 2)
                pct_200 = round(((float(buy_price) - dma) / dma) * 100, 2) if dma > 0 else 0
                
                df_hist.at[idx, 'Pct_From_18M_High'] = pct_18m
                df_hist.at[idx, 'Pct_From_3Y_High'] = pct_3y
                df_hist.at[idx, 'Pct_From_200_DMA'] = pct_200
                
            except Exception as e:
                print(f"    Error processing trade for {ticker} on {buy_date}: {e}")

    # Save back
    with csv_lock:
        df_hist.to_csv(filepath, index=False)
    print(f"Finished {filename}.\n")

def main():
    for filename, cols in HISTORY_FILES.items():
        backfill_file(filename, cols[0], cols[1], cols[2])

if __name__ == "__main__":
    main()
