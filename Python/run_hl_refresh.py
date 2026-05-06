import pandas as pd
import os
import concurrent.futures
from trading_recommendations import HighLow_Strategy, csv_lock

REC_FILE = "cached_results/recommendations.csv"

def refresh_all_hl():
    if not os.path.exists(REC_FILE):
        print("Recommendations file not found.")
        return
        
    df = pd.read_csv(REC_FILE)
    tickers = df['Ticker'].unique().tolist()
    
    print(f"Refreshing 52WkHL for {len(tickers)} tickers...")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(HighLow_Strategy, ticker, verbose=False, force_refresh=True): ticker for ticker in tickers}
        
        count = 0
        for future in concurrent.futures.as_completed(futures):
            ticker = futures[future]
            count += 1
            if count % 20 == 0:
                print(f"Processed {count}/{len(tickers)}...")
                
    print("Refresh complete.")

if __name__ == "__main__":
    refresh_all_hl()
