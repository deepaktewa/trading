import sys
from unittest.mock import MagicMock

# Mock helper_angel before importing trading_recommendations
mock_helper = MagicMock()
sys.modules['helper_angel'] = mock_helper

import pandas as pd
import os
import datetime
# Now import module under test
import trading_recommendations

def test_trading_recommendations():
    print("Testing trading_recommendations.py")
    
    # Setup mock return data
    mock_df = pd.DataFrame({
        'open': [100, 101],
        'high': [102, 103],
        'low': [99, 100],
        'close': [101, 102],
        'volume': [1000, 1100],
        'timestamp': [datetime.datetime.now() - datetime.timedelta(days=2), datetime.datetime.now() - datetime.timedelta(days=1)]
    })
    mock_df.set_index('timestamp', inplace=True)
    
    # Configure mock
    mock_helper.getHistorical_old.return_value = mock_df
    mock_helper.hist_obj = MagicMock() 

    ticker = "TEST-EQ"
    interval = 1440
    duration = 5
    cache_dir = "cache"
    # Ensure cache dir exists for test setup
    if not os.path.exists(cache_dir):
        os.makedirs(cache_dir)
        
    filename = os.path.join(cache_dir, f"{ticker}_{interval}_{duration}.csv")
    
    # Clean up before test
    if os.path.exists(filename):
        os.remove(filename)
        
    try:
        # Test 1: New file creation
        print("\nTest 1: Fetching new data...")
        # Since we mocked the module, trading_recommendations.helper_angel IS mock_helper
        
        df = trading_recommendations.stockname(ticker, interval, duration)
        print(f"Data fetched: {len(df)} rows")
        
        if os.path.exists(filename):
            print(f"PASS: File {filename} created.")
        else:
            print(f"FAIL: File {filename} not created.")
            return

        # Test 2: Reading from file, missing END GAP...
        print("\nTest 2: Reading from file, missing END GAP...")
        duration_test = 20
        filename_test = os.path.join(cache_dir, f"{ticker}_{interval}_{duration_test}.csv")

        mock_helper.getHistorical_old.reset_mock()
        mock_helper.getHistorical_old.return_value = pd.DataFrame({
             'open': [105], 'high': [106], 'low': [104], 'close': [105], 'volume': [1200],
             'timestamp': [datetime.datetime.now()]
        }).set_index('timestamp')
        
        # File covers [Today-20, Today-10]
        start_date_file = datetime.datetime.now() - datetime.timedelta(days=20)
        end_date_file = datetime.datetime.now() - datetime.timedelta(days=10)
        
        old_df = pd.DataFrame({
             'open': [90, 95], 'high': [95, 96], 'low': [85, 94], 'close': [92, 95], 'volume': [500, 600],
             'timestamp': [start_date_file, end_date_file]
        })
        old_df.set_index('timestamp', inplace=True)
        old_df.to_csv(filename_test)
        
        print(f"Created file ending {end_date_file} (approx 10 days ago).")
        print("Calling stockname with duration=20...")
        
        # Expectation: Start is fine (file starts 20 days ago), End is missing (10 days).
        # Should call API with ~10 days.
        trading_recommendations.stockname(ticker, interval, 20)
        
        if mock_helper.getHistorical_old.called:
            args, _ = mock_helper.getHistorical_old.call_args
            # args[2] is duration/missing_days
            print(f"PASS: API called. Duration requested: {args[2]}")
            if args[2] < 15: # Expecting ~10
                print("PASS: correctly identified partial fetch for end gap.")
            else:
                print(f"FAIL: Expected partial fetch (~10), got {args[2]}")
        else:
             print("FAIL: API not called for missing data.")

        # Test 3: START GAP
        print("\nTest 3: Reading from file, missing START GAP...")
        duration_test = 30
        filename_test = os.path.join(cache_dir, f"{ticker}_{interval}_{duration_test}.csv")
        
        mock_helper.getHistorical_old.reset_mock()
        mock_helper.getHistorical_old.return_value = pd.DataFrame()
        
        # File covers [Today-10, Today]
        start_date_file_recent = datetime.datetime.now() - datetime.timedelta(days=10)
        recent_df = pd.DataFrame({
             'open': [90], 'timestamp': [start_date_file_recent]
        }).set_index('timestamp')
        recent_df.to_csv(filename_test)
        
        print(f"Created file starting {start_date_file_recent} (10 days ago).")
        print("Calling stockname with duration=30 (requesting older data)...")
        
        # Expectation: File start (Today-10) > Request Start (Today-30). Gap > 1.
        # Should trigger FULL FETCH of 30 days.
        trading_recommendations.stockname(ticker, interval, 30)
        
        if mock_helper.getHistorical_old.called:
            args, _ = mock_helper.getHistorical_old.call_args
            print(f"PASS: API called. Duration requested: {args[2]}")
            if args[2] == 30:
                print("PASS: correctly triggered full fetch for start gap.")
            else:
                print(f"FAIL: Expected full fetch (30), got {args[2]}")
        else:
             print("FAIL: API not called.")

        # Test 4: Filtering returned data
        print("\nTest 4: Verified filtered return...")
        duration_test = 5 
        filename_test = os.path.join(cache_dir, f"{ticker}_{interval}_{duration_test}.csv")
        
        # Create a file with 100 days of data
        start_date_long = datetime.datetime.now() - datetime.timedelta(days=100)
        long_dates = pd.date_range(start=start_date_long, end=datetime.datetime.now(), freq='D')
        long_df = pd.DataFrame({
            'open': [100]*len(long_dates),
            'timestamp': long_dates
        }).set_index('timestamp')
        
        long_df.to_csv(filename_test)
        
        mock_helper.getHistorical_old.reset_mock()
        
        print(f"Created file with {len(long_df)} rows (100 days). Requesting duration=5...")
        result_df = trading_recommendations.stockname(ticker, interval, 5)
        
        print(f"Returned rows: {len(result_df)}")
        if len(result_df) <= 6: # approx 5 days + maybe 1 buffer
            print("PASS: Returned data is filtered to requested duration.")
        else:
            print(f"FAIL: Returned too much data: {len(result_df)}")
            
        # Check file is still intact
        file_df = pd.read_csv(filename_test)
        print(f"File rows on disk: {len(file_df)}")
        if len(file_df) >= 100:
             print("PASS: File on disk retains full history.")
        else:
             print("FAIL: File on disk was truncated.")
             
    finally:
        # Cleanup
        if os.path.exists(filename):
            os.remove(filename)
        # Cleanup test files
        for d in [5, 20, 30]:
             f = os.path.join(cache_dir, f"{ticker}_{interval}_{d}.csv")
             if os.path.exists(f):
                 os.remove(f)
                 
        if os.path.exists(cache_dir) and not os.listdir(cache_dir):
            os.rmdir(cache_dir)

if __name__ == "__main__":
    test_trading_recommendations()
