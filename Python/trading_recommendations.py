import pandas as pd
import datetime
import os
import helper_angel
from datetime import timedelta
import threading
import concurrent.futures

# Global Lock for CSV I/O
csv_lock = threading.Lock()

# --- Performance Caches ---
# Tracks scrips already verified by stockname today
# Keys: f"{ticker}_{interval}", Values: datetime of verification
VERIFIED_TICKERS_TODAY = {}

# In-memory historical data cache
# Keys: f"{ticker}_{interval}", Values: pd.DataFrame
STOCK_DATA_CACHE = {}

def fetch_history_range(ticker, interval, start_dt, end_dt):
    """
    Fetches historical data for a specific date range using helper_angel.
    Used to fill gaps without re-fetching entire duration.
    """
    try:
        if not hasattr(helper_angel, 'hist_obj') or helper_angel.hist_obj is None:
             helper_angel.login_historical()
             
        # Resolve Token
        # Reuse helper_angel's get_tokens or logic
        # helper_angel.get_tokens(ticker) might print stuff if not silenced, but we silenced it.
        
        exch = ticker[:3]
        sym = ticker[4:]
        tok = helper_angel.get_tokens(ticker)
        
        if tok is None:
            # Fallback (from helper_angel logic)
            tok = 881 
            
        time_intervals = {
            1: "ONE_MINUTE",
            3: "THREE_MINUTE",
            5: "FIVE_MINUTE",
            10: "TEN_MINUTE",
            15: "FIFTEEN_MINUTE",
            30: "THIRTY_MINUTE",
            60: "ONE_HOUR",
            1440: "ONE_DAY"
        }
        interval_str = time_intervals.get(interval, "ONE_DAY")
        
        from_str = start_dt.strftime("%Y-%m-%d %H:%M")
        to_str = end_dt.strftime("%Y-%m-%d %H:%M")
        
        historyparams = {
            "exchange": str(exch),
            "symboltoken": str(tok),
            "interval": interval_str,
            "fromdate": from_str,
            "todate": to_str
        }
        
        # Use retry logic (simplified or reuse helper)
        # helper_angel.get_candle_data_with_retry is available
        hist_data = helper_angel.get_candle_data_with_retry(helper_angel.hist_obj, historyparams, sym, retries=3)
        
        if not hist_data or 'data' not in hist_data or not hist_data['data']:
            return None
            
        df = pd.DataFrame(hist_data['data'])
        df.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # Sort and Drop Duplicates
        df.sort_index(inplace=True)
        return df

    except Exception as e:
        # print(f"Fetch range error: {e}")
        return None
def stockname(ticker, interval, duration, attempt=0, retries=3, delay=10, force_check=False):
    """
    Fetches historical data for the given ticker.
    Data is cached in a file named '{ticker}_{interval}_{duration}.csv'.
    If the file exists, it appends only the new missing days.
    Returns data only for the requested duration.
    """
    global hist_obj
    
    # --- Performance Check (Skip Angel One check if recently verified) ---
    cache_key = f"{ticker}_{interval}"
    now = datetime.datetime.now()
    
    if not force_check:
        # Step 1: Check in-memory session cache
        last_verified = VERIFIED_TICKERS_TODAY.get(cache_key)
        if last_verified and (now - last_verified).total_seconds() < 900: # 15 min
             if cache_key in STOCK_DATA_CACHE:
                  df_cached = STOCK_DATA_CACHE[cache_key]
                  cutoff = now - timedelta(days=duration)
                  return df_cached[df_cached.index >= cutoff]

        # Step 2: Check persistent recommendations.csv for today's run
        # (This helps if the session was restarted or another strategy already fetched it)
        REC_FILE = "cached_results/recommendations.csv"
        if os.path.exists(REC_FILE):
             try:
                  with csv_lock:
                       rec_df_tmp = pd.read_csv(REC_FILE)
                       ticker_rec = rec_df_tmp[rec_df_tmp['Ticker'] == ticker]
                       if not ticker_rec.empty:
                            last_proc = str(ticker_rec.iloc[0].get('Last_Processed_Date', ''))
                            if last_proc == now.strftime('%Y-%m-%d'):
                                 # Data on disk (cache folder) should be up to date for Today.
                                 # We still need to load it into memory to return it.
                                 pass # Fall through to disk read, but skip API
             except: pass

    # Ensure helper_angel is logged in for historical APIs
    try:
        if not hasattr(helper_angel, 'hist_obj') or helper_angel.hist_obj is None:
             print("Logging in to Angel One Historical API...")
             helper_angel.login_historical()
    except Exception as e:
        print(f"Error checking login status: {e}")
        helper_angel.login_historical()

    cache_dir = "cache"
    if not os.path.exists(cache_dir):
        os.makedirs(cache_dir)
    # Removing duration from filename to unify cache
    filename = os.path.join(cache_dir, f"{ticker}_{interval}.csv")
    
    # Determine if API fetch is needed
    api_fetch_needed = True
    if not force_check and os.path.exists(filename):
         # Checking file last modified or content logic?
         # Simplest: if we are here and force_check is False, 
         # we check if recommendations.csv said it was processed today.
         if os.path.exists(REC_FILE):
              try:
                   with csv_lock:
                        rec_df_tmp = pd.read_csv(REC_FILE)
                        ticker_rec = rec_df_tmp[rec_df_tmp['Ticker'] == ticker]
                        if not ticker_rec.empty:
                             last_proc = str(ticker_rec.iloc[0].get('Last_Processed_Date', ''))
                             if last_proc == now.strftime('%Y-%m-%d'):
                                  api_fetch_needed = False
              except: pass

    # Unified Cache Loading Strategy
    df = None
    full_fetch_needed = False
    if api_fetch_needed:
        # Check existing data to fetch only the delta
        if os.path.exists(filename):
            print(f"File {filename} exists. Checking for updates...")
            try:
                # Read existing data
                df = pd.read_csv(filename)
                
                # Ensure timestamp is datetime and set as index
                if 'timestamp' in df.columns:
                    df['timestamp'] = pd.to_datetime(df['timestamp'])
                    df.set_index('timestamp', inplace=True)
                elif 'date' in df.columns:
                    df['date'] = pd.to_datetime(df['date'])
                    df.set_index('date', inplace=True)
                
                if df.empty:
                    print("File is empty. Need full fetch.")
                    full_fetch_needed = True
                else:
                    df.sort_index(inplace=True)
                    file_start_date = df.index[0]
                    file_end_date = df.index[-1]
                    
                    # Normalize timezones for comparison
                    current_time = datetime.datetime.now()
                    if file_start_date.tzinfo is not None:
                         file_start_date = file_start_date.replace(tzinfo=None)
                    if file_end_date.tzinfo is not None:
                         file_end_date = file_end_date.replace(tzinfo=None)
                         
                    requested_start_date = current_time - timedelta(days=duration)
                    missing_start_days = (file_start_date - requested_start_date).days
                    
                    # Check for Start Gap
                    if missing_start_days > 5: # Only if significant gap
                        print(f"Missing data at start ({missing_start_days} days). Fetching older data...")
                        new_data = fetch_history_range(ticker, interval, requested_start_date, file_start_date)
                        print("------------------------")
                        print(new_data)
                        print("------------------------")
                        if new_data is not None and not new_data.empty:
                            if isinstance(new_data.index, pd.DatetimeIndex) and new_data.index.tz is not None:
                                 new_data.index = new_data.index.tz_localize(None)
    
                            if new_data.index[0] < file_start_date:
                                combined_df = pd.concat([df, new_data])
                                combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
                                combined_df.sort_index(inplace=True)
                                combined_df.to_csv(filename)
                                df = combined_df 
                    
                    # Check for End Gap
                    file_end_date = df.index[-1]
                    if file_end_date.tzinfo is not None:
                         file_end_date = file_end_date.replace(tzinfo=None)
    
                    missing_end_days = (current_time - file_end_date).days
                    if missing_end_days > 0:
                        fetch_allowed = True
                        if current_time.hour < 16 and missing_end_days == 1:
                            fetch_allowed = False
                        
                        if fetch_allowed:
                            new_data = helper_angel.getHistorical_old(ticker, interval, missing_end_days + 1, attempt, retries, delay)
                            if new_data is not None and not new_data.empty:
                                 # Standardize new data
                                 if 'timestamp' in new_data.columns:
                                      new_data['timestamp'] = pd.to_datetime(new_data['timestamp'])
                                      new_data.set_index('timestamp', inplace=True)
                                 
                                 if isinstance(new_data.index, pd.DatetimeIndex) and new_data.index.tz is not None:
                                      new_data.index = new_data.index.tz_localize(None)

                                 if current_time.hour < 16:
                                      today_date = pd.Timestamp.now().normalize()
                                      if new_data.index[-1].normalize() == today_date:
                                          new_data = new_data.iloc[:-1]
                                 
                                 if not new_data.empty:
                                     combined_df = pd.concat([df, new_data])
                                     combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
                                     combined_df.sort_index(inplace=True)
                                     combined_df.to_csv(filename)
                                     df = combined_df
            except Exception as e:
                print(f"Error reading/updating cache: {e}. Re-fetching all data.")
                full_fetch_needed = True
        else:
            full_fetch_needed = True

    if full_fetch_needed:
        print(f"Fetching full data for {duration} days (fresh)...")
        df = helper_angel.getHistorical_old(ticker, interval, duration, attempt, retries, delay)
        if df is not None and not df.empty:
            if 'timestamp' in df.columns:
                 df['timestamp'] = pd.to_datetime(df['timestamp'])
                 df.set_index('timestamp', inplace=True)
            elif 'date' in df.columns:
                 df['date'] = pd.to_datetime(df['date'])
                 df.set_index('date', inplace=True)
            
            if isinstance(df.index, pd.DatetimeIndex) and df.index.tz is not None:
                df.index = df.index.tz_localize(None)
            
            if datetime.datetime.now().hour < 16:
                today_date = pd.Timestamp.now().normalize()
                if not df.empty and df.index[-1].normalize() == today_date:
                    df = df.iloc[:-1]
            df.to_csv(filename)
        else:
            print(f"Warning: Full fetch for {ticker} returned None. Checking for local cache fallback.")
            if os.path.exists(filename) and df is None:
                 df = pd.read_csv(filename)
                 # ... parsing below ...

    # Final read to ensure df is loaded if we skipped everything but had file
    if not api_fetch_needed and df is None:
         if os.path.exists(filename):
              df = pd.read_csv(filename)
              if 'timestamp' in df.columns:
                   df['timestamp'] = pd.to_datetime(df['timestamp'])
                   df.set_index('timestamp', inplace=True)
              elif 'date' in df.columns:
                   df['date'] = pd.to_datetime(df['date'])
                   df.set_index('date', inplace=True)

    # Return filtered data
    if df is not None and not df.empty:
        # Standardize for return
        if not isinstance(df.index, pd.DatetimeIndex):
             if 'timestamp' in df.columns:
                  df['timestamp'] = pd.to_datetime(df['timestamp'])
                  df.set_index('timestamp', inplace=True)
             elif 'date' in df.columns:
                  df['date'] = pd.to_datetime(df['date'])
                  df.set_index('date', inplace=True)

        if isinstance(df.index, pd.DatetimeIndex) and df.index.tz is not None:
             df.index = df.index.tz_localize(None)

        # Update Session Caches
        VERIFIED_TICKERS_TODAY[cache_key] = now
        STOCK_DATA_CACHE[cache_key] = df
        
        df_filtered = df.copy()
        cutoff_date = datetime.datetime.now() - datetime.timedelta(days=duration)
        result_df = df_filtered[df_filtered.index >= cutoff_date]
        return result_df
    return success_df

    return success_df, current_status

# Updated Fantastic_Indicator with caching and optimization
def Fantastic_Indicator(ticker, verbose=True, force_refresh=False):
    import pandas_ta as ta
    import pandas as pd
    from datetime import timedelta, datetime
    import os
    
    # --- Caching Constants ---
    CACHE_DIR = "cached_results"
    REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
    HIST_FILE = os.path.join(CACHE_DIR, "fantastic_indicator_history.csv")
    
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)
        
    # --- 1. Load Cache & Determine Start Date ---
    start_date = pd.Timestamp("2000-01-01")
    now = pd.Timestamp.now()
    today_date = now.date()
    
    # Check if already processed today
    if not force_refresh and os.path.exists(REC_FILE):
        try:
             rec_df_chk = pd.read_csv(REC_FILE)
             ticker_rec = rec_df_chk[rec_df_chk['Ticker'] == ticker]
             if not ticker_rec.empty:
                  run_date = pd.to_datetime(ticker_rec.iloc[0].get('Fantastic_Run_Date')).date()
                  last_proc = pd.to_datetime(ticker_rec.iloc[0].get('Fantastic_Last_Processed_Date')).date()
                  
                  # Rule: Skip if run today AND (before market close OR already got today's candle)
                  # If we run after 4 PM, we expect last_proc to be today.
                  if run_date == today_date:
                       if now.hour < 16:
                            if verbose: print(f"Skipping {ticker} (Fantastic): Already run today.")
                            return pd.DataFrame(), {}
                       elif last_proc == today_date:
                            if verbose: print(f"Skipping {ticker} (Fantastic): Already got today's data.")
                            return pd.DataFrame(), {}
        except: pass

    # Load History to find open trades or last process date
    history_df = pd.DataFrame()
    if os.path.exists(HIST_FILE):
        try:
            history_df = pd.read_csv(HIST_FILE)
            # Ensure Date columns are datetime
            if not history_df.empty:
                history_df['Date of Buy'] = pd.to_datetime(history_df['Date of Buy'])
                # Filter for this ticker
                ticker_history = history_df[history_df['Ticker'] == ticker]
                
                if not ticker_history.empty:
                    # Find open trades (Total Days == -1)
                    open_trades = ticker_history[ticker_history['Total Days'] == -1]
                    
                    if not open_trades.empty:
                        # Scan from the earliest open trade to update it
                        start_date = open_trades['Date of Buy'].min()
                    else:
                        # No open trades, start from last buy + 1 day
                        # Or checking if last processing was complete? 
                        # User logic: "Date > minimum date in history file with -1... or... next time we dont need to recalculate"
                        # Safest is to scan from the last known signal date + some buffer or just last signal date to be sure.
                        # But simpler: scan from last buy date to verified exit?
                        # If trade is closed, we don't need to re-scan IT. We search for NEW signals after it.
                        start_date = ticker_history['Date of Buy'].max() + timedelta(days=1)
        except Exception as e:
            if verbose: print(f"Warning reading history: {e}")

    # Ensure start_date isn't future
    if start_date > pd.Timestamp.now():
        start_date = pd.Timestamp.now().normalize()
        
    # --- 2. Fetch Data with Optimization ---
    # We need data to calculate indicators.
    # To compute SMA50 and Stoch correctly, we need a buffer before start_date.
    # Buffer: 365 days (plenty for SMA50 + 252d High).
    
    # Fetch full data first (stockname handles cache/fetch efficienty)
    # We can't easily ask stockname for "partial" without potentially missing the cache consistency.
    # stockname manages its own cache. We just get the DF.
    df_full = stockname(ticker, 1440, 2000, force_check=force_refresh)
    
    if df_full is None or df_full.empty:
        if verbose: print("No data found for", ticker)
        return pd.DataFrame(), {}
    
    # Filter DF to relevant period (Start Date - Buffer)
    buffer_days = 400 # 252 for 52w high + some padding
    filter_start = start_date - timedelta(days=buffer_days)
    
    if filter_start < df_full.index[0]:
        df = df_full # Use full if request is earlier than data
    else:
        df = df_full[df_full.index >= filter_start].copy()
        
    if df.empty:
        if verbose: print("No data after filtering")
        return pd.DataFrame(), {}

    # --- 3. Calculate Indicators ---
    df['SMA10'] = df.ta.sma(length=10)
    df['SMA20'] = df.ta.sma(length=20)
    df['SMA50'] = df.ta.sma(length=50)
    
    stoch_df = df.ta.stoch(k=14, d=3, smooth_k=1)
    k_col = [c for c in stoch_df.columns if c.startswith('STOCHk')][0]
    d_col = [c for c in stoch_df.columns if c.startswith('STOCHd')][0]
    df['stoch_k_smooth'] = stoch_df[k_col]
    df['stoch_d'] = stoch_df[d_col]
    
    df['52_week_high'] = df['high'].rolling(window=252, min_periods=1).max()
    df['pct_from_52wk_high'] = ((df['close'] - df['52_week_high']) / df['52_week_high']) * 100

    # Buy Condition
    df['buy_signal'] = (
        (df['close'] < df['SMA10']) &
        (df['SMA10'] < df['SMA20']) &
        (df['SMA20'] < df['SMA50']) &
        (df['stoch_k_smooth'] < 20) &
        (df['stoch_d'] < 20) &
        (df['pct_from_52wk_high'] < -27)
    )
    
    # --- 4. Historical Backtesting / Signal Scan ---
    # Only scan where Date >= start_date
    scan_df = df[df.index >= start_date]
    signal_indices = scan_df.index[scan_df['buy_signal']]
    
    # We also need to re-evaluate OPEN trades even if they aren't 'buy_signals' today
    # (Checking for exit). But loop below is driven by 'buy_signal'. 
    # Wait, the history logic assumes we track "Buy" to "Target".
    # User said: "If timestamp matches... override".
    # And "If yesterday it was Buy but today it is HOLD, we rewrite the recommendation."
    
    # Actually, we need to iterate ALL signals found in the scan period to update history.
    
    new_history_entries = []
    
    for date in signal_indices:
        # Skip if it's the very last candle (Current Status handles this separately? 
        # User said "If recommendation is BUY also add it to history with -1")
        # So we process ALL signals including the last one.
        
        loc = df.index.get_loc(date)
        
        # We need next day to Open a trade?
        # "Next day buy" logic.
        if loc + 1 >= len(df):
            # This is a signal at the very end (Today).
            # We can't determine "Buy Price" (Next Open) yet. 
            # Or we assume next open is unknown.
            # We record it as a signal with "Pending Entry".
            # Or we use Close as proxy? 
            # Standard logic: Buy Price = Next Day Open.
            # If no next day, we can't record a "Trade" yet in historical performance, 
            # BUT user wants to record "Current Recommendation: BUY" and add to history as -1.
            # We'll mark Buy Price as "NaN" or 0 or Current Close?
            # Let's handle "Today" signal specially in Step 6.
            continue
            
        buy_date = df.index[loc + 1]
        buy_price = df.iloc[loc + 1]['open']
        target_price = buy_price * 1.05
        
        # 52w High Logic (Strictly pre-signal)
        signal_day_52wk_high = df.iloc[loc]['52_week_high']
        ref_high = signal_day_52wk_high
        pct_from_52wk = ((buy_price - ref_high) / ref_high) * 100
        
        # Check for target hit involved looking forward
        future_df = df.iloc[loc + 1:]
        success_mask = future_df['high'] >= target_price
        
        date_sell = None
        total_days = -1
        sell_price = None
        
        if success_mask.any():
            success_date = success_mask.idxmax()
            days_taken = (success_date - buy_date).days
            date_sell = success_date
            total_days = days_taken
            sell_price = target_price
        
        new_history_entries.append({
            'Ticker': ticker,
            'Date of Buy': buy_date.date(), # Store as object or string? Pandas usually demands consistency.
            'Date of Sell': date_sell.date() if date_sell else None,
            'Total Days': total_days,
            'Buy Price': buy_price,
            'Sell Price': sell_price,
            '% from 52W High': round(pct_from_52wk, 2)
        })

    # --- 5. Update History File ---
    # Merge new entries with distinct existing history
    if new_history_entries:
        new_df = pd.DataFrame(new_history_entries)
        # Convert 'Date of Buy' to datetime for merging
        new_df['Date of Buy'] = pd.to_datetime(new_df['Date of Buy'])
        
        # If history exists, we merge
        if not history_df.empty:
            # We want to overwrite rows where Ticker and Date of Buy match
            # Strategy: Drop existing rows that match new ones, then append new
            
            # Ensure types match
            history_df['Date of Buy'] = pd.to_datetime(history_df['Date of Buy'])
            
            # Filter out rows from history that are in new_df (for this Ticker)
            # Create a set of (Ticker, BuyDate) to remove
            # Since history_df might contain other tickers, only touch this ticker's rows
            
            # Mask for this ticker
            ticker_mask = history_df['Ticker'] == ticker
            other_tickers = history_df[~ticker_mask]
            this_ticker_df = history_df[ticker_mask]
            
            # Remove dates that are in new_df
            dates_to_update = new_df['Date of Buy'].unique()
            this_ticker_kept = this_ticker_df[~this_ticker_df['Date of Buy'].isin(dates_to_update)]
            
            # Combine
            updated_ticker_history = pd.concat([this_ticker_kept, new_df], ignore_index=True)
            final_history = pd.concat([other_tickers, updated_ticker_history], ignore_index=True)
        else:
            final_history = new_df
            
        # Save
        final_history.to_csv(HIST_FILE, index=False)
        history_df = final_history # Update local verify var
    else:
        # No new CLOSED/processed entries, but stick to existing
        final_history = history_df

    # --- 6. Handle Current Status & Recommendations Cache ---
    last_row = df.iloc[-1]
    is_buy_signal = bool(last_row['buy_signal'])
    
    current_status = {
        'ticker': ticker,
        'date': df.index[-1].date(),
        'close': last_row['close'],
        'sma10': last_row['SMA10'],
        'sma20': last_row['SMA20'],
        'sma50': last_row['SMA50'],
        'stoch_k': last_row['stoch_k_smooth'],
        'stoch_d': last_row['stoch_d'],
        '52_week_high': last_row['52_week_high'],
        'pct_from_52wk_high': last_row['pct_from_52wk_high'],
        'buy_signal': is_buy_signal
    }
    
    # If Current BUY, add to history as Open Trade (-1)
    # The 'buy_date' would be next valid trading day? We don't know it. 
    # Usually we treat "Tomorrow" as buy date.
    # For now, let's just log it in 'recommendations.csv'. 
    # User said: "If recommendation is BUY also add it to history with -1... Start Date = Tomorrow?"
    # Problem: 'Date of Buy' needs a date. If we use End Date + 1, it's a guess.
    # But for 'fantastic_indicator_history.csv', let's hold off adding "Future" trades unless strict requirement.
    # User: "If recommendation is BUY also add it to history with -1 in total days"
    # I will add it with Date = Current Date + 1 Day (Estimation) or Current Date?
    # Logic: Signal on T, Buy on T+1. 
    # I will verify if this ticker/date is already in history (maybe we ran this yesterday).
    
    if is_buy_signal:
        # Tentative Buy Date = Today + 1
        tentative_buy_date = df.index[-1] + timedelta(days=1)
        # Check if already there
        # (Re-load history or use final_history)
        exists = False
        if not final_history.empty:
             # Check (Ticker, Date)
             # Be careful with timestamp vs date
             mask = (final_history['Ticker'] == ticker) & (final_history['Date of Buy'] == tentative_buy_date)
             if mask.any():
                 exists = True
        
        if not exists:
             # Append pending trade
             new_entry = {
                'Ticker': ticker,
                'Date of Buy': tentative_buy_date, 
                'Date of Sell': None,
                'Total Days': -1,
                'Buy Price': None, # We don't know open yet
                'Sell Price': None,
                '% from 52W High': round(current_status['pct_from_52wk_high'], 2) # Approximation using today's metric
            }
             pending_df = pd.DataFrame([new_entry])
             if not final_history.empty:
                 final_history = pd.concat([final_history, pending_df], ignore_index=True)
             else:
                 final_history = pending_df
             
             final_history.to_csv(HIST_FILE, index=False)

    # Update recommendations.csv
    now_ts = pd.Timestamp.now()
    today_str = now_ts.strftime('%Y-%m-%d')
    
    rec_entry = {
        'Ticker': ticker,
        'Last_Processed_Date': today_str,
        'Fantastic_Last_Processed_Date': current_status['date'].strftime('%Y-%m-%d'),
        'Fantastic_Signal': 'BUY' if is_buy_signal else 'HOLD',
        'Fantastic_Buy_Price': round(current_status['close'], 2) if is_buy_signal else None,
        'Fantastic_Sell_Price': None,
        'Pct_From_52W_High': round(current_status['pct_from_52wk_high'], 2),
        'Fantastic_Run_Date': today_str
    }
    
    with csv_lock:
        rec_df = pd.DataFrame()
        if os.path.exists(REC_FILE):
            rec_df = pd.read_csv(REC_FILE, dtype=str)  # Read all as str to avoid float64 dtype issues
            
        # Update or Append
        if not rec_df.empty and (rec_df['Ticker'] == ticker).any():
            idx = rec_df[rec_df['Ticker'] == ticker].index
            for key, val in rec_entry.items():
                rec_df.at[idx[0], key] = str(val) if val is not None else ''
        else:
            rec_df = pd.concat([rec_df, pd.DataFrame([rec_entry]).astype(str)], ignore_index=True)
            
        rec_df.to_csv(REC_FILE, index=False)

    if verbose:
        print("\n" + "="*30)
        print(f"FANTASTIC INDICATOR REPORT FOR {ticker}")
        print("="*30)
        print(f"Current Recommendation: {rec_entry['Fantastic_Signal']}")
        # (Optional: Print last few history rows)

    # Return filtered success_df for this ticker from the GLOBAL history
    # so the UI shows correct data
    if not final_history.empty:
        ticker_history_ret = final_history[final_history['Ticker'] == ticker].copy()
        # Convert back to readable format if needed?
        return ticker_history_ret, current_status
    else:
        return pd.DataFrame(), current_status

# df = Fantastic_Indicator("NSE:JIOFIN-EQ")
# print(df.tail()) # df is tuple now, need to fix main block

def read_scrips_from_sheet(sheet_name="Sheet3.1"):
    try:
        from oauth2client.service_account import ServiceAccountCredentials
        from gspread_pandas import Spread
        
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive"
        ]
        
        if not os.path.exists("gspread-creds.json"):
            print("Error: gspread-creds.json not found.")
            return []
            
        creds = ServiceAccountCredentials.from_json_keyfile_name("gspread2.json", scope)
        spread = Spread("TradeLogBook",sheet=sheet_name,creds=creds)
        
        # Read the sheet into a dataframe
        df_sheet = spread.sheet_to_df(index=None)
        
        # --- Filter: Net Profit Last Year >= 180 ---
        if "Net Profit Last Year" in df_sheet.columns:
            try:
                # Clean: Remove commas, handle strings
                # Use a temporary column to avoid corrupting if needed, but we just need scrips
                col_name = "Net Profit Last Year"
                # Ensure string, replace commas, strip
                clean_series = df_sheet[col_name].astype(str).str.replace(",", "").str.strip()
                # Coerce to numeric
                numeric_series = pd.to_numeric(clean_series, errors='coerce')
                
                # Apply Filter
                # Keep rows where >= 180 or NaN? usually assume exclude NaN
                df_sheet = df_sheet[numeric_series >= 180]
                print(f"Filtered by Net Profit >= 180. Stocks remaining: {len(df_sheet)}")
            except Exception as e:
                print(f"Warning: Could not filter by Net Profit: {e}")
                
        # -------------------------------------------
        
        if 'scrip' in df_sheet.columns:
            scrips = df_sheet['scrip'].dropna().unique().tolist()
            # Filter logic: alphanumeric only, skip purely numeric
            valid_scrips = [str(s).strip() for s in scrips if str(s).strip() and not str(s).strip().isdigit()]
            return valid_scrips
        else:
            print(f"Column 'scrip' not found in {sheet_name}")
            return []
            
    except Exception as e:
        print(f"Error reading Google Sheet: {e}")
        return []

def get_all_scrips_data(sheet_name="Sheet3.1"):
    """
    Reads the full 'Sheet3.1' from 'TradeLogBook' and returns the DataFrame.
    """
    try:
        from oauth2client.service_account import ServiceAccountCredentials
        from gspread_pandas import Spread
        
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive"
        ]
        
        # Check creds
        creds_file = "gspread2.json"
        if not os.path.exists(creds_file):
            if os.path.exists("gspread-creds.json"):
                creds_file = "gspread-creds.json"
            else:
                print("Error: Credentials file not found.")
                return pd.DataFrame()
            
        creds = ServiceAccountCredentials.from_json_keyfile_name(creds_file, scope)
        spread = Spread("TradeLogBook", sheet=sheet_name, creds=creds)
        
        # Read the sheet into a dataframe
        df_sheet = spread.sheet_to_df(index=None)
        return df_sheet
            
    except Exception as e:
        print(f"Error reading Google Sheet data: {e}")
        return pd.DataFrame()



 

def rename_cache_files():
    """
    Renames existing cache files to remove the '_2000' suffix.
    Format change: NSE:TICKER_1440_2000.csv -> NSE:TICKER_1440.csv
    """
    cache_dir = "cache"
    if not os.path.exists(cache_dir):
        print("No cache directory found.")
        return
        
    files = os.listdir(cache_dir)
    count = 0
    for f in files:
        if f.endswith("_2000.csv"):
            old_path = os.path.join(cache_dir, f)
            new_name = f.replace("_2000.csv", ".csv")
            new_path = os.path.join(cache_dir, new_name)
            
            # If new file already exists (rare but possible if run multiple times or overlapping), skip or overwrite?
            # Safe approach: Only rename if target doesn't exist
            if not os.path.exists(new_path):
                os.rename(old_path, new_path)
                count += 1
            else:
                # Merge?
                print(f"Target {new_name} exists. Skipping {f}")
    
    print(f"Renamed {count} files.")



def Envelope_Strategy(ticker, verbose=True, save_to_file=True, force_refresh=False):
    """
    Implements the Envelope Strategy.
    - 200 SMA (200 day simple moving average) = Mid Line
    - High Line = Mid Line * 1.13 (+13%)
    - Low Line = Mid Line * 0.87 (-13%)
    
    Signals:
    - Buy (Low Line): Low <= Low Line * 1.05
    - Buy (Mid Line): Low <= Mid Line
    - Sell: High >= High Line * 0.97
    
    History:
    - Multiple open buys allowed.
    - Single Sell closes ALL open buys.
    """
    import pandas as pd
    import os
    import datetime
    
    CACHE_DIR = "cached_results"
    ENV_HIST_FILE = os.path.join(CACHE_DIR, "envelope_history.csv")
    REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
    
    now = datetime.datetime.now()
    today_date = now.date()
    
    # Check if already processed today
    if not force_refresh and os.path.exists(REC_FILE):
        try:
             rec_df_chk = pd.read_csv(REC_FILE)
             ticker_rec = rec_df_chk[rec_df_chk['Ticker'] == ticker]
             if not ticker_rec.empty:
                  run_date = pd.to_datetime(ticker_rec.iloc[0].get('Envelope_Run_Date')).date()
                  last_proc = pd.to_datetime(ticker_rec.iloc[0].get('Envelope_Last_Processed_Date')).date()
                  
                  if run_date == today_date:
                       if now.hour < 16:
                            if verbose: print(f"Skipping {ticker} (Env): Already run today.")
                            return
                       elif last_proc == today_date:
                            if verbose: print(f"Skipping {ticker} (Env): Already got today's data.")
                            return
        except: pass

    # --- 1. Fetch Data ---
    # Need enough data for 200 SMA. 2000 days is plenty.
    df = stockname(ticker, 1440, 2000, force_check=force_refresh)
    
    if df is None or df.empty:
        if verbose: print(f"{ticker}: No data found.")
        return

    # Ensure DatetimeIndex
    if not isinstance(df.index, pd.DatetimeIndex):
         if 'date' in df.columns:
             df.set_index(pd.to_datetime(df['date']), inplace=True)
         elif 'timestamp' in df.columns:
             df.set_index(pd.to_datetime(df['timestamp']), inplace=True)

    # Sort
    df.sort_index(inplace=True)
    
    # --- 2. Calculate Indicators (200 SMA Envelope) ---
    # Normalize columns
    df.columns = [c.lower() for c in df.columns]
    
    if 'close' not in df.columns or 'low' not in df.columns or 'high' not in df.columns: 
        print(f"{ticker}: Missing required open/high/low/close columns.")
        return

    # Calculate 200 SMA (Mid Line)
    # Using 'close' for SMA is standard, though user didn't specify source for SMA. Assuming 'close'.
    df['mid_line'] = df['close'].rolling(window=200).mean()
    
    # Calculate Bands
    df['high_line'] = df['mid_line'] * 1.13
    df['low_line'] = df['mid_line'] * 0.87
    
    # Target Conditions
    df['buy_target_low'] = df['low_line'] * 1.05
    df['buy_target_mid'] = df['mid_line'] # Just Mid Line
    df['sell_target'] = df['high_line'] * 0.97
    
    # 52 Week High Calculation for Dashboard
    df['52_week_high'] = df['high'].rolling(window=252, min_periods=1).max()
    df['pct_from_52wk_high'] = ((df['close'] - df['52_week_high']) / df['52_week_high']) * 100
    
    # --- 3. Determine Start Point (Resume or New) ---
    start_date = pd.Timestamp.now() - pd.DateOffset(years=2) # Default simulation window
    
    # Load History to Resume
    # For Envelope, we can have multiple open trades.
    # We need to find the "Last Processed Date" for this ticker to avoid re-scanning.
    # But checking "Last Processed" is tricky if we have multiple entries. 
    # We can look for the MAX date of any activity for this ticker.
    
    history_records = []
    open_trades = [] # List of dicts: { 'Buy Date': ..., 'Buy Price': ..., 'Type': ... }
    last_processed_date = None
    
    # If batch mode (not saving), we assume no concurrent writes, so no lock needed for read.
    # If saving, we might be fighting others.
    
    # helper context manager for conditional lock
    from contextlib import nullcontext
    lock_context = csv_lock if save_to_file else nullcontext()
    
    with lock_context:
        if os.path.exists(ENV_HIST_FILE):
            try:
                hist_df = pd.read_csv(ENV_HIST_FILE)
                hist_df['Buy Date'] = pd.to_datetime(hist_df['Buy Date'], format='mixed')
                hist_df['Sell Date'] = pd.to_datetime(hist_df['Sell Date'], format='mixed')
                
                # Filter for this ticker
                ticker_hist = hist_df[hist_df['Ticker'] == ticker].sort_values('Buy Date')
                
                if not ticker_hist.empty:
                    # Find the latest date we have "seen"
                    # It could be a Buy Date or Sell Date
                    max_buy = ticker_hist['Buy Date'].max()
                    max_sell = ticker_hist['Sell Date'].max()
                    
                    # Handle NaT
                    if pd.isna(max_sell): max_sell = pd.Timestamp.min
                    if pd.isna(max_buy): max_buy = pd.Timestamp.min
                    
                    last_processed_date = max(max_buy, max_sell)
                    
                    if last_processed_date != pd.Timestamp.min:
                         start_date = last_processed_date + pd.Timedelta(days=1)
                    
                    # Identify Open Trades
                    # Rows where Sell Date is NaT/Null
                    pending = ticker_hist[ticker_hist['Sell Date'].isna()]
                    for _, row in pending.iterrows():
                        open_trades.append({
                            'Buy Date': row['Buy Date'],
                            'Buy Price': row['Buy Price'],
                            'Type': row['Signal Type']
                        })
                        
            except Exception as e:
                print(f"Error reading envelope history: {e}")
                hist_df = pd.DataFrame()

    # Filter DF for Simulation
    df_sim = df[df.index >= start_date].copy()
    
    if df_sim.empty:
        if verbose: print(f"{ticker} (Env): No new data.")
        return

    # --- 4. Loop Logic ---
    updated_history = False
    
    # For Recommendation (Last Candle)
    latest_signal = "HOLD"
    
    for date, row in df_sim.iterrows():
        # Indicators must be valid
        if pd.isna(row['mid_line']):
            continue
            
        # 1. Check SELL Signal (Priority: If we have open trades, check for exit first? Or does order matter?)
        # User: "if Sell signal found then apply to all open trades"
        # We should check high first? 
        # Usually we check Open/Low/High. If High hits sell target.
        
        sell_triggered = False
        if open_trades:
            # Check Sell Condition: High >= Sell Target
            if row['high'] >= row['sell_target']:
                sell_triggered = True
                # Close ALL open trades
                for trade in open_trades:
                    # Calculate stats
                    buy_price = trade['Buy Price']
                    sell_price = row['high'] # Best case? Or Sell Target? 
                    
                    gain_pct = ((sell_price - buy_price) / buy_price) * 100
                    days_held = (date - trade['Buy Date']).days
                    
                    history_records.append({
                        'Ticker': ticker,
                        'Buy Date': trade['Buy Date'],
                        'Verify_Key': str(trade['Buy Date']), # Helper to find row
                        'Signal Type': trade['Type'],
                        'Buy Price': buy_price,
                        'Sell Date': date,
                        'Sell Price': sell_price,
                        'Gain %': gain_pct,
                        'Days Held': days_held
                    })
                
                open_trades = [] # All closed
                updated_history = True

        # 2. Check BUY Signal
        
        buy_signal_type = None
        buy_price = None
        
        # Priority: Low Line Buy < Mid Line Buy? (Lower is better?)
        # "When low price <= low line * 1.05" -> Low Line Buy
        if row['low'] <= row['buy_target_low']:
            buy_signal_type = "Low Line Buy"
            buy_price = row['low']
        # "When low price <= mid line" -> Mid Line Buy
        elif row['low'] <= row['buy_target_mid']: # Else if or independent?
            # If it hits Low Line, it definitely hits Mid Line (since Low < Mid).
            # So Low Line is a "stronger" signal. We should prioritize it.
            buy_signal_type = "Mid Line Buy"
            buy_price = row['low']
            
        if buy_signal_type:
            # Check if we already have an open trade of this type
            already_open = any(t['Type'] == buy_signal_type for t in open_trades)
            
            if not already_open:
                # Found a Buy (and unique type)
                # Create Open Trade
                open_trades.append({
                    'Buy Date': date,
                    'Buy Price': buy_price,
                    'Type': buy_signal_type
                })
                
                # Record it (Open State) for history
                updated_history = True

        # Capture Latest Recommendation Signal
        # Capture Latest Recommendation Signal
        if date == df.index[-1]:
            if sell_triggered: 
                latest_signal = "SELL" # If we sold today
                latest_price_sell = row['high']
                latest_price_buy = None
            elif buy_signal_type:
                latest_signal = buy_signal_type # "Low Line Buy" or "Mid Line Buy"
                latest_price_buy = buy_price
                latest_price_sell = None
            else:
                latest_signal = "HOLD"
                latest_price_buy = None
                latest_price_sell = None

    # --- 5. Save History ---
    if not save_to_file:
         # Return results for batch processing
         return {
             'ticker': ticker,
             'history_records': history_records if updated_history else [],
             'open_trades': open_trades,
             'updated_history': updated_history,
             'latest_signal': latest_signal,
             'latest_price_buy': latest_price_buy,
             'latest_price_sell': latest_price_sell,
             'last_date': df_sim.index[-1]
         }

    if updated_history:
        with csv_lock:
            # Reload Full File to be safe (if not already in memory correctly)
            if os.path.exists(ENV_HIST_FILE):
                 full_hist = pd.read_csv(ENV_HIST_FILE)
            else:
                 full_hist = pd.DataFrame(columns=['Ticker', 'Buy Date', 'Signal Type', 'Buy Price', 'Sell Date', 'Sell Price', 'Gain %', 'Days Held'])
    
            # We need to UPDATE rows in full_hist where we found a Sell.
            # history_records contains the COMPLETED version of trades that might be in file as OPEN.
            
            for rec in history_records:
                # Find row to update: Ticker + Buy Date + Type
                # Using verify key (Buy Date string) might be safest if formats match.
                # Ensure Buy Date is datetime in DF
                full_hist['Buy Date'] = pd.to_datetime(full_hist['Buy Date'], format='mixed')
                
                mask = (full_hist['Ticker'] == ticker) & \
                       (full_hist['Buy Date'] == rec['Buy Date']) & \
                       (full_hist['Signal Type'] == rec['Signal Type'])
                
                if mask.any():
                    # Update existing row
                    full_hist.loc[mask, 'Sell Date'] = rec['Sell Date']
                    full_hist.loc[mask, 'Sell Price'] = rec['Sell Price']
                    full_hist.loc[mask, 'Gain %'] = rec['Gain %']
                    full_hist.loc[mask, 'Days Held'] = rec['Days Held']
                else:
                    # This was a NEW trade opened AND closed in this session?
                    # Append it.
                    # Remove extra key
                    clean_rec = {k:v for k,v in rec.items() if k != 'Verify_Key'}
                    clean_rec_df = pd.DataFrame([clean_rec])
                    if full_hist.empty:
                        full_hist = clean_rec_df
                    else:
                        full_hist = pd.concat([full_hist, clean_rec_df], ignore_index=True)
                    
            # Now handle currently OPEN trades (that are NOT in history file yet, OR need to remain open).
            for trade in open_trades:
                # Check existence
                mask = (full_hist['Ticker'] == ticker) & \
                       (full_hist['Buy Date'] == trade['Buy Date']) & \
                       (full_hist['Signal Type'] == trade['Type'])
                       
                if not mask.any():
                    # It's new. Add as Open.
                    # Construct Open Record
                    open_rec = {
                         'Ticker': ticker,
                         'Buy Date': trade['Buy Date'],
                         'Signal Type': trade['Type'],
                         'Buy Price': trade['Buy Price'],
                         'Sell Date': None,
                         'Sell Price': None,
                         'Gain %': None,
                         'Days Held': None
                    }
                    open_rec_df = pd.DataFrame([open_rec])
                    if full_hist.empty:
                        full_hist = open_rec_df
                    else:
                        full_hist = pd.concat([full_hist, open_rec_df], ignore_index=True)
                    
            # Save
            full_hist.to_csv(ENV_HIST_FILE, index=False)

    # --- 6. Update Recommendations ---
    # Load Master Recommendations
    with csv_lock:
        if os.path.exists(REC_FILE):
            master_rec = pd.read_csv(REC_FILE, dtype=str)  # Read all as str to prevent dtype mismatch
        else:
            master_rec = pd.DataFrame()
            
        last_date = df_sim.index[-1].strftime('%Y-%m-%d')
        today_str = pd.Timestamp.now().strftime('%Y-%m-%d')
        
        # Update/Add Columns
        rec_entry = {
            'Ticker': ticker,
            'Last_Processed_Date': today_str,
            'Envelope_Signal': latest_signal,
            'Envelope_Last_Processed_Date': last_date,
            'Envelope_Buy_Price': str(latest_price_buy) if latest_price_buy is not None else '',
            'Envelope_Sell_Price': str(latest_price_sell) if latest_price_sell is not None else '',
            'Pct_From_52W_High': str(round(df.iloc[-1]['pct_from_52wk_high'], 2)),
            'Envelope_Run_Date': today_str
        }
        
        if not master_rec.empty and 'Ticker' in master_rec.columns:
            if ticker in master_rec['Ticker'].values:
                idx = master_rec[master_rec['Ticker'] == ticker].index[0]
                for key, val in rec_entry.items():
                    master_rec.at[idx, key] = str(val) if val is not None else ''
            else:
                 # Add new row (careful to preserve other cols)
                 rec_df = pd.DataFrame([rec_entry])
                 master_rec = pd.concat([master_rec, rec_df], ignore_index=True)
        else:
            master_rec = pd.DataFrame([rec_entry])
            
        master_rec.to_csv(REC_FILE, index=False)
    
    if verbose:
        print(f"Envelope for {ticker}: {latest_signal}")

def HighLow_Strategy(ticker, verbose=True, force_refresh=False):
    """
    Implements the 52 Week High Low Strategy.
    - 18 Month Rolling Window for High/Low.
    - Buy if Open <= 18m_Low * 1.05
    - Sell if Close >= 18m_High * 0.95
    """
    import pandas as pd
    import os
    import datetime
    
    CACHE_DIR = "cached_results"
    HL_HIST_FILE = os.path.join(CACHE_DIR, "52WkHL_history.csv")
    REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
    
    now = datetime.datetime.now()
    today_date = now.date()
    
    # Check if already processed today
    if not force_refresh and os.path.exists(REC_FILE):
        try:
             rec_df_chk = pd.read_csv(REC_FILE)
             ticker_rec = rec_df_chk[rec_df_chk['Ticker'] == ticker]
             if not ticker_rec.empty:
                  run_date = pd.to_datetime(ticker_rec.iloc[0].get('HighLow_Run_Date')).date()
                  last_proc = pd.to_datetime(ticker_rec.iloc[0].get('HighLow_Last_Processed_Date')).date()
                  
                  if run_date == today_date:
                       if now.hour < 16:
                            if verbose: print(f"Skipping {ticker} (HL): Already run today.")
                            return
                       elif last_proc == today_date:
                            if verbose: print(f"Skipping {ticker} (HL): Already got today's data.")
                            return
        except: pass
    
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)
        
    # --- 1. Fetch Data ---
    # Need 2 years simulation + 18 months lookback (~3.5 years). 
    # 2000 days is approx 5.5 years, sufficient.
    df = stockname(ticker, 1440, 2000, force_check=force_refresh)
    
    if df is None or df.empty:
        if verbose: print(f"{ticker}: No data found.")
        return

    # Ensure DatetimeIndex
    if not isinstance(df.index, pd.DatetimeIndex):
         if 'date' in df.columns:
             df.set_index(pd.to_datetime(df['date']), inplace=True)
         elif 'timestamp' in df.columns:
             df.set_index(pd.to_datetime(df['timestamp']), inplace=True)

    # Sort
    df.sort_index(inplace=True)
    
    # --- 2. Calculate Indicators (Rolling 18 Months) ---
    # 18 Months ~ 548 Days. 
    # Using '548D' rolling window requires a datetime index.
    
    # We need the PREVIOUS 18 months data for the current candle.
    # So we calculate rolling min/max and SHIFT by 1 (to not include today).
    
    # Note: 'open' and 'close' columns might need normalization if casing matches
    # Normalize columns to lowercase for easy access
    df.columns = [c.lower() for c in df.columns]
    
    if 'open' not in df.columns or 'close' not in df.columns: 
        print(f"{ticker}: Missing open/close columns.")
        return

    # Rolling 18 Months (approx 548 Days)
    # min_periods=200 to ensure we have enough data (approx 6-8 months minimum?) 
    # User said "last 18 months data". We try to get full 18m.
    # Rolling on Time vs Number of candles.
    # Time-based rolling is safer for calendar duration.
    
    df['roll_min_18m'] = df['low'].rolling(window='548D', min_periods=300).min()
    df['roll_max_18m'] = df['high'].rolling(window='548D', min_periods=300).max()
    
    # 52 Week High calc for Dashboard
    df['52_week_high'] = df['high'].rolling(window=252, min_periods=1).max() # Not time based? 252 candles approx 1 year
    # Ensure consistency with time based? 
    # For now, rolling(252) candles is standard approximation.
    df['pct_from_52wk_high'] = ((df['close'] - df['52_week_high']) / df['52_week_high']) * 100
    
    # Shift by 1 so that at row 'i', we compare with stats of i-1 backwards
    # However, 'rolling(closed='left')' is not standard in pandas old versions? 
    # Standard rolling includes current row. So we shift the RESULT by 1.
    df['prev_low_18m'] = df['roll_min_18m'].shift(1)
    df['prev_high_18m'] = df['roll_max_18m'].shift(1)
    
    # Logic Targets
    df['buy_target'] = df['prev_low_18m'] * 1.05
    df['sell_target'] = df['prev_high_18m'] * 0.95
    
    # --- 3. Determine Start Point (Resume or New) ---
    start_date = pd.Timestamp.now() - pd.DateOffset(years=2) # Default: Last 2 Years
    
    # Load History to Resume
    history_records = []
    resume_mode = False
    in_trade = False
    last_low_entry = None
    
    if os.path.exists(HL_HIST_FILE):
        try:
            hist_df = pd.read_csv(HL_HIST_FILE)
            hist_df['Low Found Date'] = pd.to_datetime(hist_df['Low Found Date'], format='mixed')
            hist_df['High Found Date'] = pd.to_datetime(hist_df['High Found Date'], format='mixed')
            
            # Filter for this ticker
            ticker_hist = hist_df[hist_df['Ticker'] == ticker].sort_values('Low Found Date')
            
            if not ticker_hist.empty:
                # Check Last Record
                last_rec = ticker_hist.iloc[-1]
                
                # If High Found is empty/null, we are IN TRADE
                if pd.isna(last_rec['High Found Date']) or str(last_rec['High Found Date']) == 'NaT' or str(last_rec['High Found Date']) == '':
                    in_trade = True
                    last_low_entry = {
                        'Ticker': ticker,
                        'Low Found Date': last_rec['Low Found Date'],
                        'Low Found Price': last_rec['Low Found Price']
                    }
                    # Resume scanning for HIGH from Low Date + 1
                    start_date = last_rec['Low Found Date'] + pd.Timedelta(days=1)
                else:
                    # Trade Closed. Resume scanning for LOW from High Date + 1
                    last_high_date = pd.to_datetime(last_rec['High Found Date'])
                    start_date = last_high_date + pd.Timedelta(days=1)
                
                resume_mode = True
        except Exception as e:
            print(f"Error reading history: {e}")
            
    # Filter DF for Simulation
    df_sim = df[df.index >= start_date].copy()
    
    if df_sim.empty:
        if verbose: print(f"{ticker}: No new data to process.")
        return

    # --- 4. Loop Logic ---
    new_rows = []
    
    processed_count = 0
    latest_signal = "HOLD" # Default
    
    for date, row in df_sim.iterrows():
        processed_count += 1
        
        # Check if valid rolling data exists
        if pd.isna(row['prev_low_18m']) or pd.isna(row['prev_high_18m']):
            continue
            
        is_today_minus_1 = (date.date() == (pd.Timestamp.now() - pd.Timedelta(days=1)).date())
        # Actually simplest check for "Recommendation": If date == last_available_date
        is_last_candle = (date == df.index[-1])
        
        if not in_trade:
            # Look for Low (Buy Signal)
            # Condition: Low <= Low_18m * 1.05
            if row['low'] <= row['buy_target']:
                # LOW FOUND
                in_trade = True
                last_low_entry = {
                    'Ticker': ticker,
                    'Low Found Date': date,
                    'Low Found Price': row['low'] # Using Low as per instructions
                }
                
                # Create partial record
                # We defer writing to history until loop ends (or batch) - but we must handle "pending" in file
                # If this is a historical catch, run till end.

        else:
            # In Trade: Look for High (Sell Signal)
            # Condition: High >= High_18m * 0.95
            if row['high'] >= row['sell_target']:
                # HIGH FOUND - Trade Close
                # Calculate Stats
                gain_pct = ((row['high'] - last_low_entry['Low Found Price']) / last_low_entry['Low Found Price']) * 100
                days_held = (date - last_low_entry['Low Found Date']).days
                
                full_record = {
                    'Ticker': ticker,
                    'Low Found Date': last_low_entry['Low Found Date'],
                    'Low Found Price': last_low_entry['Low Found Price'],
                    'High Found Date': date,
                    'High Found Price': row['high'],
                    'Days Held': days_held,
                    'Gain %': round(gain_pct, 2)
                }
                new_rows.append(full_record)
                
                in_trade = False
                last_low_entry = None
                
                     
    # --- 5. Save History ---
    # We need to Handle:
    # A) New Completed Trades (new_rows) -> Append to CSV
    # B) Open Trade (last_low_entry) -> Update/Ensure it is in CSV as "Incomplete"
    
    # Read fresh history again to be safe? Or just append.
    # Ideally: Remove old incomplete for this ticker, append new completed + new incomplete.
    
    all_history = pd.DataFrame()
    if os.path.exists(HL_HIST_FILE):
        all_history = pd.read_csv(HL_HIST_FILE)
        
    # Append completed
    if new_rows:
        new_df = pd.DataFrame(new_rows)
        # Ensure columns match
        all_history = pd.concat([all_history, new_df], ignore_index=True)
        
    # Handle Incomplete
    if not all_history.empty:
        # Columns might be numeric or object. 
        # Identify open trades: High Found Date is NaN
        # Delete old open trades for THIS ticker
        condition = (all_history['Ticker'] == ticker) & (all_history['High Found Date'].isna())
        all_history = all_history[~condition]
        
    if in_trade and last_low_entry:
        open_record = {
            'Ticker': ticker,
            'Low Found Date': last_low_entry['Low Found Date'],
            'Low Found Price': last_low_entry['Low Found Price'],
            'High Found Date': None,
            'High Found Price': None,
            'Days Held': None,
            'Gain %': None
        }
        open_record_df = pd.DataFrame([open_record])
        if all_history.empty:
            all_history = open_record_df
        else:
            # Drop empty columns from open_record_df to avoid FutureWarning about all-NA entries
            all_history = pd.concat([all_history, open_record_df.dropna(axis=1, how='all')], ignore_index=True)
        
    all_history.to_csv(HL_HIST_FILE, index=False)
    
    # --- 6. Update Recommendations ---
    
    # Calculate Signal Independent of Trade State (Last Candle)
    last_row = df_sim.iloc[-1]
    last_date = df_sim.index[-1] # Explicitly define last_date
    
    # --- 6. Update Recommendations ---
    
    # Calculate Signal Independent of Trade State (Last Candle)
    last_row = df_sim.iloc[-1]
    last_date = df_sim.index[-1].strftime('%Y-%m-%d')
    today_str = pd.Timestamp.now().strftime('%Y-%m-%d')
    
    latest_signal = "HOLD"
    latest_price_buy = None
    latest_price_sell = None
    
    # Use formatted targets for prices if needed, or actual row values
    if last_row['low'] <= last_row['buy_target']:
        latest_signal = "BUY"
        latest_price_buy = last_row['buy_target'] # Signal Price is the Limit/Target or Close? Usually Target
    elif last_row['high'] >= last_row['sell_target']:
        latest_signal = "SELL"
        latest_price_sell = last_row['sell_target']
    
    # Update/Insert row for this ticker
    with csv_lock:
        rec_df = pd.DataFrame()
        if os.path.exists(REC_FILE):
             rec_df = pd.read_csv(REC_FILE, dtype=str)  # Read all as str to avoid float64 dtype issues
        
        if rec_df.empty:
             rec_df = pd.DataFrame(columns=['Ticker'])
             
        if 'Ticker' not in rec_df.columns:
             rec_df['Ticker'] = "" 
             
        idx = rec_df[rec_df['Ticker'] == ticker].index
        
        new_rec = {
            'Ticker': ticker,
            'Last_Processed_Date': today_str,
            'HighLow_Signal': latest_signal,
            'HighLow_Last_Processed_Date': last_date,
            'HighLow_Buy_Price': str(latest_price_buy) if latest_price_buy is not None else '',
            'HighLow_Sell_Price': str(latest_price_sell) if latest_price_sell is not None else '',
            'Pct_From_52W_High': str(round(df.iloc[-1]['pct_from_52wk_high'], 2)),
            'HighLow_Run_Date': today_str
        }
        
        if not idx.empty:
            for key, val in new_rec.items():
                rec_df.at[idx[0], key] = str(val) if val is not None else ''
        else:
            new_rec_df = pd.DataFrame([new_rec])
            rec_df = pd.concat([rec_df, new_rec_df], ignore_index=True)
            
        rec_df.to_csv(REC_FILE, index=False)
    
    if verbose:
        print(f"52WkHL for {ticker}: {latest_signal}")





def run_parallel_envelope(tickers, workers=10, progress_callback=None):
    """
    Runs Envelope Strategy on a list of tickers in parallel.
    Uses ThreadPoolExecutor.
    Optimized: Collects results in memory and performs SINGLE batch write.
    """
    import pandas as pd
    import os
    import concurrent.futures
    
    total = len(tickers)
    print(f"Starting parallel execution for {total} tickers with {workers} workers.")
    
    results = []
    completed_count = 0
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        # Pass save_to_file=False to avoid individual file locking/writing
        futures = {executor.submit(Envelope_Strategy, ticker, verbose=False, save_to_file=False): ticker for ticker in tickers}
        
        for future in concurrent.futures.as_completed(futures):
            ticker = futures[future]
            completed_count += 1
            
            # Progress Callback
            if progress_callback:
                progress_callback(completed_count, total)
                
            try:
                res = future.result()
                if res:
                    results.append(res)
            except Exception as e:
                print(f"Error processing {ticker}: {e}")
                
    print(f"Parallel execution done. Aggregating {len(results)} results to disk...")
    
    if not results:
        return

    # --- Bulk Save ---
    CACHE_DIR = "cached_results"
    ENV_HIST_FILE = os.path.join(CACHE_DIR, "envelope_history.csv")
    REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
    
    with csv_lock:
        # 1. Update History
        if os.path.exists(ENV_HIST_FILE):
             full_hist = pd.read_csv(ENV_HIST_FILE)
        else:
             full_hist = pd.DataFrame(columns=['Ticker', 'Buy Date', 'Signal Type', 'Buy Price', 'Sell Date', 'Sell Price', 'Gain %', 'Days Held'])
        
        if 'Buy Date' in full_hist.columns:
            full_hist['Buy Date'] = pd.to_datetime(full_hist['Buy Date'], format='mixed')
            
        new_rows = []
        
        # We can optimize updates by creating a lookup
        # Key: (Ticker, Buy Date str, Signal Type) -> Index
        # Date string formatting must match. Safe to use Timestamp comparison?
        # Let's iterate. Batch size is finite.
        
        # To make it faster: Separation of Updates vs Inserts
        # But we need to check existence.
        
        for res in results:
            ticker = res['ticker']
            
            # A. Process Closed History Records (Updates to Open, or New Closed)
            for rec in res['history_records']:
                # clean keys
                clean_rec = {k:v for k,v in rec.items() if k != 'Verify_Key'}
                
                # Check for existing open trade
                mask = (full_hist['Ticker'] == ticker) & \
                       (full_hist['Buy Date'] == rec['Buy Date']) & \
                       (full_hist['Signal Type'] == rec['Signal Type'])
                
                if mask.any():
                    # Update existing
                    full_hist.loc[mask, 'Sell Date'] = rec['Sell Date']
                    full_hist.loc[mask, 'Sell Price'] = rec['Sell Price']
                    full_hist.loc[mask, 'Gain %'] = rec['Gain %']
                    full_hist.loc[mask, 'Days Held'] = rec['Days Held']
                else:
                    # Append new
                    new_rows.append(clean_rec)
            
            # B. Process Open Trades (New Opens)
            for trade in res['open_trades']:
                mask = (full_hist['Ticker'] == ticker) & \
                       (full_hist['Buy Date'] == trade['Buy Date']) & \
                       (full_hist['Signal Type'] == trade['Type'])
                
                if not mask.any():
                     # Add as Open
                     open_rec = {
                         'Ticker': ticker,
                         'Buy Date': trade['Buy Date'],
                         'Signal Type': trade['Type'],
                         'Buy Price': trade['Buy Price'],
                         'Sell Date': None,
                         'Sell Price': None,
                         'Gain %': None,
                         'Days Held': None
                     }
                     new_rows.append(open_rec)

        if new_rows:
            full_hist = pd.concat([full_hist, pd.DataFrame(new_rows)], ignore_index=True)
            
        full_hist.to_csv(ENV_HIST_FILE, index=False)
        
        # 2. Update Recommendations
        if os.path.exists(REC_FILE):
             master_rec = pd.read_csv(REC_FILE)
        else:
             master_rec = pd.DataFrame()
             
        # Create a DF from results for fast update
        # We want to upsert based on Ticker
        
        updates = []
        for res in results:
            updates.append({
                'Ticker': res['ticker'],
                'Last_Processed_Date': pd.Timestamp.now().strftime('%Y-%m-%d'),
                'Envelope_Signal': res['latest_signal'],
                'Envelope_Last_Processed_Date': res['last_date'],
                'Envelope_Buy_Price': res.get('latest_price_buy'),
                'Envelope_Sell_Price': res.get('latest_price_sell'),
                'Envelope_Run_Date': pd.Timestamp.now().strftime('%Y-%m-%d')
            })
            
        updates_df = pd.DataFrame(updates)
        
        if not master_rec.empty and 'Ticker' in master_rec.columns:
            # Merge logic:
            # Drop existing rows for these tickers? Or Update?
            # Update is safer to preserve other columns.
            
            # Set index for easy update
            master_rec.set_index('Ticker', inplace=True)
            updates_df.set_index('Ticker', inplace=True)
            
            # Update columns
            master_rec.update(updates_df)
            
            # Append new tickers
            # Index in updates_df that are NOT in master_rec
            new_tickers = updates_df.index.difference(master_rec.index)
            if not new_tickers.empty:
                master_rec = pd.concat([master_rec, updates_df.loc[new_tickers]])
            
            master_rec.reset_index(inplace=True)
        else:
            master_rec = updates_df
            # If it was empty, it might not have had Ticker col if constructed from dict list without index reset
            if 'Ticker' not in master_rec.columns:
                 master_rec.reset_index(inplace=True) # Ticker moves from index to col
                 
        master_rec.to_csv(REC_FILE, index=False)
        
    print("Bulk save complete.")

def run_strategies(ticker):
    print(f"\n--- Processing {ticker} ---")
    HighLow_Strategy(ticker)
    Envelope_Strategy(ticker)



def clean_today_candles(verbose=True):
    """
    Utility to remove today's candle from all cache files.
    This is useful if incomplete candles were fetched (before market close)
    and we want to force a re-fetch of the full day later.
    """
    import os
    import pandas as pd
    
    CACHE_DIR = "cache"
    if not os.path.exists(CACHE_DIR):
        if verbose: print(f"Cache directory {CACHE_DIR} not found.")
        return

    today_date = pd.Timestamp.now().normalize()
    files = [f for f in os.listdir(CACHE_DIR) if f.endswith(".csv")]
    
    count = 0
    cleaned = 0
    
    print(f"Checking {len(files)} files in {CACHE_DIR} for incomplete candles ({today_date.date()})...")
    
    for f in files:
        filepath = os.path.join(CACHE_DIR, f)
        try:
            # Read only last few lines to check date? Or full read?
            # Full read is safer for CSV structure.
            df = pd.read_csv(filepath)
            
            if df.empty:
                continue
                
            # Check Index
            if 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df.set_index('timestamp', inplace=True)
            elif 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
                df.set_index('date', inplace=True)
            
            if isinstance(df.index, pd.DatetimeIndex):
                # Normalize timezones
                if df.index.tz is not None:
                     df.index = df.index.tz_localize(None)
                
                if not df.empty:
                    last_date = df.index[-1].normalize()
                    
                    if last_date == today_date:
                        if verbose: print(f"Cleaning {f}: Removing {last_date.date()}")
                        df = df.iloc[:-1]
                        df.to_csv(filepath)
                        cleaned += 1
            
            count += 1
        except Exception as e:
            print(f"Error processing {f}: {e}")
            
    print(f"Cleanup Complete. Scanned {count} files. Removed today's candle from {cleaned} files.")

if __name__ == "__main__":
    # Standard usage
    pass
