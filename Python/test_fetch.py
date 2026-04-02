import helper_angel
import pandas as pd

def test_fetch_reliance():
    print("Logging into Angel One Historical API...")
    helper_angel.login_historical()
    
    ticker = "NSE:RELIANCE-EQ"
    interval = 1440 # 1 Day
    duration = 30 # 30 Days back
    
    print(f"\nFetching {interval} min candles for {ticker} over {duration} days...")
    
    # helper_angel.getHistorical_old fetches historical candlestick data
    df = helper_angel.getHistorical_old(ticker, interval, duration)
    
    if df is not None and not df.empty:
        print("\nSuccessfully fetched data! Here are the latest 5 rows:")
        print(df.tail(5))
        print(f"\nTotal rows fetched: {len(df)}")
    else:
        print("\nFailed to fetch data or dataframe is empty.")

if __name__ == "__main__":
    test_fetch_reliance()
