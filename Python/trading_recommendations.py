import pandas as pd
import datetime
import os
import helper_angel
from datetime import timedelta
import threading
import concurrent.futures
from ta.volatility import BollingerBands
from ta.momentum import RSIIndicator
import numpy as np

# Compatibility patch for pandas_ta: newer numpy removed np.NaN
if not hasattr(np, 'NaN'):
    np.NaN = np.nan

# Global Lock for CSV I/O
csv_lock = threading.Lock()

# --- Performance Caches ---
# Tracks scrips already verified by stockname today
# Keys: f"{ticker}_{interval}", Values: datetime of verification
VERIFIED_TICKERS_TODAY = {}

# In-memory historical data cache
# Keys: f"{ticker}_{interval}", Values: pd.DataFrame
STOCK_DATA_CACHE = {}

# Super Strategy History Cache (optimized for batch refreshes)
SUPER_STRATEGY_HISTORY_CACHE = None

def clear_super_strategy_cache():
    """Clears the Super Strategy history cache to force a reload from disk."""
    global SUPER_STRATEGY_HISTORY_CACHE
    SUPER_STRATEGY_HISTORY_CACHE = None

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

def sync_stock_data(ticker, interval=1440, verbose=True):
    """
    Synchronizes historical data for a ticker from 2021-01-01 to today/yesterday.
    16:00 Rule: If current time >= 16:00, fetch up to today. Else up to yesterday.
    """
    now = datetime.datetime.now()
    start_dt = datetime.datetime(2021, 1, 1)
    
    # 16:00 Cutoff Logic
    if now.hour >= 16:
        end_dt = now
    else:
        end_dt = now - datetime.timedelta(days=1)
    
    duration = (end_dt - start_dt).days + 1
    
    if verbose:
        print(f"Syncing {ticker} from {start_dt.date()} to {end_dt.date()} ({duration} days)...")
    
    # Ensure login
    if not hasattr(helper_angel, 'hist_obj') or helper_angel.hist_obj is None:
        helper_angel.login_historical()
        
    df = helper_angel.getHistorical_old(ticker, interval, duration)
    
    # Robust Retry: If fetch fails (e.g. Invalid Token), try one relogin
    if df is None or df.empty:
        if verbose: print(f"Fetch failed for {ticker}. Retrying with fresh login...")
        helper_angel.login_historical()
        df = helper_angel.getHistorical_old(ticker, interval, duration)
    
    if df is not None and not df.empty:
        # Standardize
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df.set_index('timestamp', inplace=True)
        elif 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
        if isinstance(df.index, pd.DatetimeIndex) and df.index.tz is not None:
            df.index = df.index.tz_localize(None)
            
        cache_dir = "cache"
        if not os.path.exists(cache_dir):
            os.makedirs(cache_dir)
        filename = os.path.join(cache_dir, f"{ticker}_{interval}.csv")
        df.to_csv(filename)
        
        # Update Session Caches
        cache_key = f"{ticker}_{interval}"
        STOCK_DATA_CACHE[cache_key] = df
        VERIFIED_TICKERS_TODAY[cache_key] = now
        
        return df
    else:
        if verbose:
            print(f"Warning: Sync for {ticker} returned no data.")
        return None

def stockname(ticker, interval, duration, attempt=0, retries=3, delay=10, allow_fetch=True):
    """
    Fetches historical data for the given ticker.
    - If allow_fetch=False (Strategy mode): Uses local cache if available.
    - If cache missing: Triggers sync_stock_data automatically.
    - If allow_fetch=True (Sync mode): Updates the local cache.
    """
    global hist_obj
    cache_key = f"{ticker}_{interval}"
    now = datetime.datetime.now()
    cache_dir = "cache"
    filename = os.path.join(cache_dir, f"{ticker}_{interval}.csv")

    # Step 1: Handle Missing Cache (Always Fetch)
    if not os.path.exists(filename):
        print(f"Cache miss for {ticker}. Running initial sync...")
        df = sync_stock_data(ticker, interval)
        if df is not None and not df.empty:
             cutoff = now - timedelta(days=duration)
             return df[df.index >= cutoff]
        return None

    # Step 2: Handle Existing Cache
    if not allow_fetch:
        # Strictly read from disk if session cache missing
        if cache_key not in STOCK_DATA_CACHE:
             try:
                  df = pd.read_csv(filename)
                  if 'timestamp' in df.columns:
                       df['timestamp'] = pd.to_datetime(df['timestamp'])
                       df.set_index('timestamp', inplace=True)
                  elif 'date' in df.columns:
                       df['date'] = pd.to_datetime(df['date'])
                       df.set_index('date', inplace=True)
                  if isinstance(df.index, pd.DatetimeIndex) and df.index.tz is not None:
                       df.index = df.index.tz_localize(None)
                  STOCK_DATA_CACHE[cache_key] = df
             except Exception as e:
                  print(f"Error reading cache for {ticker}: {e}")
                  return None
        
        df_cached = STOCK_DATA_CACHE[cache_key]
        cutoff = now - timedelta(days=duration)
        return df_cached[df_cached.index >= cutoff]

    else:
        # allow_fetch=True: Run Sync logic to update
        df = sync_stock_data(ticker, interval)
        if df is not None and not df.empty:
             cutoff = now - timedelta(days=duration)
             return df[df.index >= cutoff]
        return None

def sync_all_cached_tickers(interval=1440):
    """
    Iterates through all files in the cache directory and syncs them.
    """
    cache_dir = "cache"
    if not os.path.exists(cache_dir):
        print("No cache directory found.")
        return
        
    files = [f for f in os.listdir(cache_dir) if f.endswith(f"_{interval}.csv")]
    total = len(files)
    print(f"Syncing {total} cached tickers...")
    
    for i, f in enumerate(files):
        # Filename format: NSE:TICKER_1440.csv
        ticker = f.replace(f"_{interval}.csv", "")
        print(f"[{i+1}/{total}] Syncing {ticker}")
        try:
            sync_stock_data(ticker, interval, verbose=False)
        except Exception as e:
            print(f"Error syncing {ticker}: {e}")
            
    print("Market Data Sync Complete.")

# =============================================================================
# SHARED HELPERS — buy-time price context (18m high, 3yr high, 200 DMA)
# =============================================================================

def compute_price_context_cols(df):
    """Adds rolling context columns to df in-place. Call once after loading OHLC df.
    Requires 'high' and 'close' columns (lowercase)."""
    df['_ctx_18m_high'] = df['high'].rolling(window=378, min_periods=1).max()
    df['_ctx_3y_high']  = df['high'].rolling(window=756, min_periods=1).max()
    df['_ctx_200_dma']  = df['close'].rolling(window=200, min_periods=1).mean()
    return df


def get_buy_context(df, buy_date, buy_price):
    """Returns dict of 3 pct metrics relative to rolling highs/DMA at buy_date.
    buy_date can be Timestamp, date, or str. buy_price is float."""
    try:
        import pandas as pd
        buy_ts = pd.Timestamp(buy_date)
        # Use exact row if available, else the last row on or before buy_date
        if buy_ts in df.index:
            row = df.loc[buy_ts]
        else:
            candidates = df[df.index <= buy_ts]
            if candidates.empty:
                return {'pct_buy_from_18m_high': None, 'pct_buy_from_3y_high': None, 'pct_buy_from_200_dma': None}
            row = candidates.iloc[-1]
        h18 = float(row['_ctx_18m_high'])
        h3y = float(row['_ctx_3y_high'])
        dma = float(row['_ctx_200_dma'])
        bp  = float(buy_price)
        return {
            'pct_buy_from_18m_high': round((bp - h18) / h18 * 100, 2) if h18 > 0 else None,
            'pct_buy_from_3y_high':  round((bp - h3y) / h3y * 100, 2) if h3y > 0 else None,
            'pct_buy_from_200_dma':  round((bp - dma) / dma * 100, 2) if dma > 0 else None,
        }
    except Exception:
        return {'pct_buy_from_18m_high': None, 'pct_buy_from_3y_high': None, 'pct_buy_from_200_dma': None}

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
        
    # Simulation start will be dynamic from cache
    start_date = None
    now = pd.Timestamp.now()
    today_date = now.date()
    
    # --- 1. Skip logic ---
    if not force_refresh and os.path.exists(REC_FILE):
        try:
             rec_df_chk = pd.read_csv(REC_FILE)
             ticker_rec = rec_df_chk[rec_df_chk["Ticker"] == ticker]
             if not ticker_rec.empty:
                  run_date = pd.to_datetime(ticker_rec.iloc[0].get("Fantastic_Run_Date")).date()
                  last_proc = pd.to_datetime(ticker_rec.iloc[0].get("Fantastic_Last_Processed_Date")).date()
                  if run_date == today_date:
                       if now.hour < 16:
                            if verbose: print(f"Skipping {ticker} (Fantastic): Already run today.")
                            return pd.DataFrame(), {}
                       elif last_proc == today_date:
                            if verbose: print(f"Skipping {ticker} (Fantastic): Already got todays data.")
                            return pd.DataFrame(), {}
        except: pass

    # --- 2. Load History for this Ticker ---
    global_history = pd.DataFrame()
    last_processed_date = None
    if os.path.exists(HIST_FILE):
        try:
            global_history = pd.read_csv(HIST_FILE)
            if not global_history.empty:
                global_history["Date of Buy"] = pd.to_datetime(global_history["Date of Buy"])
                ticker_history = global_history[global_history["Ticker"] == ticker].sort_values("Date of Buy").copy()
                
                if not ticker_history.empty:
                    # Find maximum of 'Date of Buy' and 'Date of Sell' (if exists)
                    max_buy = ticker_history['Date of Buy'].max()
                    max_sell = pd.to_datetime(ticker_history['Date of Sell']).max() if 'Date of Sell' in ticker_history.columns else pd.Timestamp.min
                    if pd.isna(max_sell): max_sell = pd.Timestamp.min
                    last_processed_date = max(max_buy, max_sell)
            else:
                ticker_history = pd.DataFrame()
        except:
            ticker_history = pd.DataFrame()
    else:
        ticker_history = pd.DataFrame()

    if not force_refresh and last_processed_date:
        start_date = last_processed_date + pd.Timedelta(days=1)
    else:
        start_date = None

    # --- 3. Fetch Data ---
    # Strategies now strictly use cache (allow_fetch=False). 
    # force_refresh only controls the skip logic above.
    df_full = stockname(ticker, 1440, 2000, allow_fetch=False)
    if df_full is None or df_full.empty:
        if verbose: print("No data found for", ticker)
        return pd.DataFrame(), {}
    
    if start_date is None:
        start_date = df_full.index[0]
    
    buffer_days = 400 
    filter_start = start_date - timedelta(days=buffer_days)
    df = df_full[df_full.index >= filter_start].copy()
    if df.empty: return pd.DataFrame(), {}

    # --- 4. Indicators ---
    # Use min_periods=1 for rolling windows to support new stocks
    df["SMA10"] = df["close"].rolling(window=10, min_periods=1).mean()
    df["SMA20"] = df["close"].rolling(window=20, min_periods=1).mean()
    df["SMA50"] = df["close"].rolling(window=50, min_periods=1).mean()
    stoch_df = df.ta.stoch(k=4, d=3, smooth_k=3)
    k_col = [c for c in stoch_df.columns if c.startswith("STOCHk")][0]
    d_col = [c for c in stoch_df.columns if c.startswith("STOCHd")][0]
    df["stoch_k_smooth"] = stoch_df[k_col]
    df["stoch_d"] = stoch_df[d_col]
    df["52_week_high"] = df["high"].rolling(window=252, min_periods=1).max()
    df["pct_from_52wk_high"] = ((df["close"] - df["52_week_high"]) / df["52_week_high"]) * 100
    df["18m_high"] = df["high"].rolling(window=378, min_periods=1).max()
    df["3yr_high"] = df["high"].rolling(window=756, min_periods=1).max()
    df["200_dma"] = df["close"].rolling(window=200, min_periods=1).mean()

    # --- 4. Special Selection Filters ---
    df["pct_from_3yr_high"] = ((df["close"] - df["3yr_high"]) / df["3yr_high"]) * 100

    df["buy_condition"] = (
        (df["close"] < df["SMA10"]) &
        (df["SMA10"] < df["SMA20"]) &
        (df["SMA20"] < df["SMA50"]) &
        (df["stoch_k_smooth"] < 20) &
        (df["stoch_d"] < 20) &
        (df["pct_from_52wk_high"] < -27)
    )
    
    # --- 5. Signal Scan (State machine) ---
    # We use a positional loop to easily look at the next candle for entry
    # and to ensure we don't pick up signals before start_date
    buy_cond_arr = df["buy_condition"].values
    high_arr = df["high"].values
    open_arr = df["open"].values
    dates = df.index
    
    start_idx = 0
    # Find the index for start_date
    for i in range(len(df)):
        if df.index[i] >= start_date:
            start_idx = i
            break
            
    for i in range(start_idx, len(df)):
        current_date = dates[i]
        
        # Check Entry
        if buy_cond_arr[i]:
            has_open_buy = False
            if not ticker_history.empty:
                if (ticker_history['Total Days'] == -1).any():
                    has_open_buy = True
            
            if not has_open_buy:
                # Entry found, Buy on next candle (next available open)
                if i + 1 < len(df):
                    buy_date = dates[i + 1]
                    buy_price = open_arr[i + 1]
                    ref_high_at_signal = df.iloc[i]["52_week_high"]
                    pct_from_52wk = ((buy_price - ref_high_at_signal) / ref_high_at_signal) * 100
                    
                    new_rec = {
                        'Ticker': ticker,
                        'Date of Buy': buy_date.date(),
                        'Date of Sell': None,
                        'Total Days': -1,
                        'Buy Price': round(float(buy_price), 2),
                        'Sell Price': None,
                        '% from 52W High': round(float(pct_from_52wk), 2),
                        'Pct_From_18M_High': round(((buy_price - df.iloc[i]["18m_high"]) / df.iloc[i]["18m_high"]) * 100, 2),
                        'Pct_From_3Y_High': round(((buy_price - df.iloc[i]["3yr_high"]) / df.iloc[i]["3yr_high"]) * 100, 2),
                        'Pct_From_200_DMA': round(((buy_price - df.iloc[i]["200_dma"]) / df.iloc[i]["200_dma"]) * 100, 2) if df.iloc[i]["200_dma"] > 0 else 0
                    }
                    ticker_history = pd.concat([ticker_history, pd.DataFrame([new_rec])], ignore_index=True)
                    # Convert to datetime for proper comparisons later
                    ticker_history['Date of Buy'] = pd.to_datetime(ticker_history['Date of Buy'])
        
        # Check Exit
        if not ticker_history.empty:
            open_mask = (ticker_history['Total Days'] == -1)
            if open_mask.any():
                tr_idx = ticker_history[open_mask].index[-1]
                b_price = ticker_history.at[tr_idx, 'Buy Price']
                b_date = ticker_history.at[tr_idx, 'Date of Buy']
                
                target_price = b_price * 1.05
                # Exit can happen on the SAME day as buy if high reaches target, 
                # but logic says we buy at open, so we check high of that day onwards
                if current_date.date() >= b_date.date() and high_arr[i] >= target_price:
                    ticker_history.at[tr_idx, 'Date of Sell'] = current_date.strftime('%Y-%m-%d')
                    ticker_history.at[tr_idx, 'Sell Price'] = round(float(target_price), 2)
                    delta = current_date.date() - b_date.date()
                    ticker_history.at[tr_idx, 'Total Days'] = int(delta.days)

    # --- 6. Save back to global history ---
    if not global_history.empty:
        other_tickers = global_history[global_history['Ticker'] != ticker]
        final_history = pd.concat([other_tickers, ticker_history], ignore_index=True)
    else:
        final_history = ticker_history
        
    final_history.to_csv(HIST_FILE, index=False)

    # --- 7. Recommendations ---
    last_rec = {}
    signal = ""
    buy_price = ""
    sell_price = ""
    buy_date_str = ""
    sell_date_str = ""
    
    if not ticker_history.empty:
        last_item = ticker_history.iloc[-1]
        is_open = (last_item['Total Days'] == -1)
        
        if is_open:
            signal = "BUY"
            buy_price = last_item['Buy Price']
            buy_date_str = pd.to_datetime(last_item['Date of Buy']).strftime('%Y-%m-%d')
            # Show target price even when open
            sell_price = round(float(buy_price) * 1.05, 2)
        else:
            # Only report SELL if it happened today
            sell_date_obj = pd.to_datetime(last_item['Date of Sell']).date()
            if sell_date_obj == today_date:
                signal = "SELL"
                buy_price = last_item['Buy Price']
                buy_date_str = pd.to_datetime(last_item['Date of Buy']).strftime('%Y-%m-%d')
                sell_price = last_item['Sell Price']
                sell_date_str = sell_date_obj.strftime('%Y-%m-%d')
            else:
                signal = "" # No active trade, no new signal

    last_rec = {
        'Ticker': ticker,
        'Fantastic_Signal': signal,
        'Fantastic_Buy_Price': buy_price if pd.notna(buy_price) else '',
        'Fantastic_Sell_Price': sell_price if pd.notna(sell_price) else '',
        'Fantastic_Buy_Date': buy_date_str,
        'Fantastic_Sell_Date': sell_date_str,
        'Pct_From_52W_High': round(df.iloc[-1]['pct_from_52wk_high'], 2),
        'Pct_From_3Yr_High': round(df.iloc[-1]['pct_from_3yr_high'], 2),
        'Fantastic_Last_Processed_Date': df.index[-1].strftime('%Y-%m-%d'),
        'Fantastic_Run_Date': today_date.strftime('%Y-%m-%d')
    }

    with csv_lock:
        rdf = pd.DataFrame()
        if os.path.exists(REC_FILE):
            rdf = pd.read_csv(REC_FILE, dtype=str)
        
        # Merge or Update
        if not rdf.empty and (rdf['Ticker'] == ticker).any():
            idx = rdf[rdf['Ticker'] == ticker].index[0]
            for k, v in last_rec.items():
                rdf.at[idx, k] = str(v) if v is not None and v != '' else ''
        else:
            rdf = pd.concat([rdf, pd.DataFrame([last_rec]).astype(str)], ignore_index=True)
        
        rdf.to_csv(REC_FILE, index=False)

    if verbose:
        print(f"FANTASTIC REPORT FOR {ticker}: {last_rec['Fantastic_Signal'] if last_rec['Fantastic_Signal'] else 'NO SIGNAL'}")

    current_status = {
        'ticker': ticker,
        'date': df.index[-1].date(),
        'close': df.iloc[-1]['close'],
        'pct_from_52wk_high': df.iloc[-1]['pct_from_52wk_high'],
        'buy_signal': last_rec['Fantastic_Signal'] == 'BUY'
    }

    if not final_history.empty:
        ticker_history_ret = final_history[final_history['Ticker'] == ticker].copy()
        return ticker_history_ret, current_status
    else:
        return pd.DataFrame(), current_status


# df = Fantastic_Indicator("NSE:JIOFIN-EQ")
# print(df.tail()) # df is tuple now, need to fix main block

def read_scrips_from_sheet(sheet_name="Sheet3.1 5Apr"):
    try:
        from oauth2client.service_account import ServiceAccountCredentials
        from gspread_pandas import Spread
        
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive"
        ]
        
        if not os.path.exists("gspread-creds.json"):
            print("Warning: gspread-creds.json not found.")
            return None  # None = credentials missing (show error in UI)
            
        creds = ServiceAccountCredentials.from_json_keyfile_name("gspread2.json", scope)
        spread = Spread("TradeLogBook",sheet=sheet_name,creds=creds)
        
        # Read the sheet into a dataframe
        df_sheet = spread.sheet_to_df(index=None)
        
        # --- Filter: Net Profit Last Year >= 180 ---
        if "Net Profit Last Year" in df_sheet.columns:
            try:
                col_name = "Net Profit Last Year"
                clean_series = df_sheet[col_name].astype(str).str.replace(",", "").str.strip()
                numeric_series = pd.to_numeric(clean_series, errors='coerce')
                df_sheet = df_sheet[numeric_series >= 180]
                print(f"Filtered by Net Profit >= 180. Stocks remaining: {len(df_sheet)}")
            except Exception as e:
                print(f"Warning: Could not filter by Net Profit: {e}")
                
        if 'scrip' in df_sheet.columns:
            scrips = df_sheet['scrip'].dropna().unique().tolist()
            valid_scrips = [str(s).strip() for s in scrips if str(s).strip() and not str(s).strip().isdigit()]
            return valid_scrips
        else:
            print(f"Column 'scrip' not found in {sheet_name}")
            return _read_scrips_from_recommendations()
            
    except Exception as e:
        print(f"Error reading Google Sheet: {e}. Credentials may be invalid.")
        return None  # None = connection failure (show error in UI)


def get_scrips_metadata(sheet_name="Sheet3.1"):
    """
    Returns a dictionary mapping cleaned tickers to their 'Market Cap' (LC/MC/SC).
    Defaults to 'MC' if not found.
    """
    try:
        from oauth2client.service_account import ServiceAccountCredentials
        from gspread_pandas import Spread
        
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        if not os.path.exists("gspread-creds.json"):
            return {}
            
        creds = ServiceAccountCredentials.from_json_keyfile_name("gspread2.json", scope)
        spread = Spread("TradeLogBook", sheet=sheet_name, creds=creds)
        df_sheet = spread.sheet_to_df(index=None)
        
        metadata = {}
        if 'scrip' in df_sheet.columns and 'Market Cap' in df_sheet.columns:
            for _, row in df_sheet.iterrows():
                scrip = str(row['scrip']).strip()
                if not scrip or scrip.isdigit(): continue
                # Basic normalization to match ticker format
                clean_scrip = scrip.replace("NSE:", "").replace("-EQ", "").strip()
                mcap = str(row['Market Cap']).strip().upper()
                if mcap not in ["LC", "MC", "SC"]:
                    mcap = "MC"
                metadata[clean_scrip] = mcap
        return metadata
    except Exception as e:
        print(f"Error fetching metadata: {e}")
        return {}


def _read_scrips_from_recommendations():
    """Fallback: reads ticker list from cached_results/recommendations.csv."""
    REC_FILE = os.path.join("cached_results", "recommendations.csv")
    if not os.path.exists(REC_FILE):
        print("No recommendations.csv found either. Cannot determine ticker list.")
        return []
    try:
        rec_df = pd.read_csv(REC_FILE, dtype=str)
        if 'Ticker' in rec_df.columns:
            tickers = rec_df['Ticker'].dropna().unique().tolist()
            tickers = [t.strip() for t in tickers if t.strip()]
            print(f"Fallback: loaded {len(tickers)} tickers from recommendations.csv")
            return tickers
    except Exception as e:
        print(f"Error reading recommendations.csv for fallback: {e}")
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
    - Buy (Low Line): Low <= Low Line * 1.025
    - Buy (Mid Line): Low <= Mid Line
    - Sell: High >= High Line * 0.975
    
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
    # Strictly use cache. force_refresh only controls the skip logic above.
    df = stockname(ticker, 1440, 2000, allow_fetch=False)
    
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
    df['mid_line'] = df['close'].rolling(window=200, min_periods=1).mean()
    
    # Calculate Bands
    df['high_line'] = df['mid_line'] * 1.13
    df['low_line'] = df['mid_line'] * 0.87
    
    # Target Conditions
    df['buy_target_low'] = df['low_line'] * 1.025
    df['buy_target_mid'] = df['mid_line'] # Just Mid Line
    df['sell_target'] = df['high_line'] * 0.975
    
    # 52 Week High Calculation for Dashboard
    df['52_week_high'] = df['high'].rolling(window=252, min_periods=1).max()
    df['pct_from_52wk_high'] = ((df['close'] - df['52_week_high']) / df['52_week_high']) * 100
    df['18m_high'] = df['high'].rolling(window=378, min_periods=1).max()
    df['3yr_high'] = df['high'].rolling(window=756, min_periods=1).max()
    df['pct_from_3yr_high'] = ((df['close'] - df['3yr_high']) / df['3yr_high']) * 100
    
    # --- 3. Determine Start Point (Resume or New) ---
    # simulation start will be set after loading data or from history
    start_date = None 
    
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

    if force_refresh or start_date is None:
        start_date = df.index[0]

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
            
        # 1. Check SELL Signal (Priority: High hits Env Top)
        # Docstring logic: High >= High Line * 0.975
        sell_triggered = False
        
        if open_trades:
            if row['high'] >= row['sell_target']:
                sell_price = row['sell_target']
                for trade in open_trades:
                    buy_price = trade['Buy Price']
                    gain_pct = ((sell_price - buy_price) / buy_price) * 100
                    days_held = (date - trade['Buy Date']).days
                    
                    history_records.append({
                        'Ticker': ticker,
                        'Buy Date': trade['Buy Date'],
                        'Verify_Key': str(trade['Buy Date']),
                        'Signal Type': trade['Type'],
                        'Buy Price': buy_price,
                        'Sell Date': date,
                        'Sell Price': sell_price,
                        'Gain %': gain_pct,
                        'Days Held': days_held,
                        'Pct_From_18M_High': trade.get('Pct_From_18M_High'),
                        'Pct_From_3Y_High': trade.get('Pct_From_3Y_High'),
                        'Pct_From_200_DMA': trade.get('Pct_From_200_DMA')
                    })
                
                open_trades = []
                updated_history = True
                sell_triggered = True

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
            # RULE: No new Buy of the SAME type while an open trade of that type exists.
            # e.g., a Mid Line Buy won't stack on another open Mid Line Buy.
            # But a Low Line Buy CAN open alongside an existing Mid Line Buy.
            already_open = any(t['Type'] == buy_signal_type for t in open_trades)
            
            if not already_open:
                open_trades.append({
                    'Buy Date': date,
                    'Buy Price': buy_price,
                    'Type': buy_signal_type,
                    'Pct_From_18M_High': round(((buy_price - row['18m_high']) / row['18m_high']) * 100, 2),
                    'Pct_From_3Y_High': round(((buy_price - row['3yr_high']) / row['3yr_high']) * 100, 2),
                    'Pct_From_200_DMA': round(((buy_price - row['mid_line']) / row['mid_line']) * 100, 2) if row['mid_line'] > 0 else 0
                })
                updated_history = True

        # Capture Latest Recommendation Signal
        if date == df.index[-1]:
            if sell_triggered:
                latest_signal = "SELL"
                latest_price_sell = row['sell_target']
                latest_price_buy = None
            elif buy_signal_type:
                latest_signal = buy_signal_type  # "Low Line Buy" or "Mid Line Buy"
                latest_price_buy = buy_price
                latest_price_sell = row['sell_target']
            else:
                latest_signal = "HOLD"
                latest_price_buy = None
                latest_price_sell = row['sell_target']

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
             'latest_buy_date': rec_buy_date,
             'latest_sell_date': rec_sell_date,
             'pct_buy_cmp': pct_buy_cmp,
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
                         'Days Held': None,
                         'Pct_From_18M_High': trade.get('Pct_From_18M_High'),
                         'Pct_From_3Y_High': trade.get('Pct_From_3Y_High')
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
        
        # Resolve Recommendation Details (Show active trade if HOLD)
        rec_buy_price = latest_price_buy
        rec_sell_price = latest_price_sell
        rec_buy_date = ""
        rec_sell_date = ""
        
        if latest_signal == "SELL":
            rec_sell_date = last_date
            # We don't have the original buy date of 'exactly' what closed 
            # (since we closed everything), but for display, we can leave it empty
            # or try to find it in history_records from this run.
            if history_records:
                rec_buy_date = history_records[-1]['Buy Date'].strftime('%Y-%m-%d')
                rec_buy_price = history_records[-1]['Buy Price']
        elif open_trades:
            # We have open trades (either newly opened or simply held over).
            # Give preference to displaying 'Low Line Buy' if one exists in the stack.
            low_lines = [t for t in open_trades if t['Type'] == 'Low Line Buy']
            if low_lines:
                chosen_trade = low_lines[-1]
            else:
                chosen_trade = open_trades[-1]
                
            latest_signal = chosen_trade['Type']  # Force recommendation tag to match the chosen trade
            rec_buy_date = chosen_trade['Buy Date'].strftime('%Y-%m-%d')
            rec_buy_price = chosen_trade['Buy Price']
            rec_sell_price = df.iloc[-1]['sell_target']
        # Calculate Pct_Buy_From_CMP
        pct_buy_cmp = ""
        cmp_val = df.iloc[-1]['close']
        if rec_buy_price and cmp_val:
            try:
                # User: "Calculate the percent 'Envelope_Buy_Price' is wrt to CMP"
                # Updated requested formula: (CMP - Buy Price) / Buy Price * 100
                pct_buy_cmp = str(round(((float(cmp_val) - float(rec_buy_price)) / float(rec_buy_price)) * 100, 2))
            except: pass

        # Update/Add Columns
        rec_entry = {
            'Ticker': ticker,
            'Last_Processed_Date': today_str,
            'Envelope_Signal': latest_signal,
            'Envelope_Last_Processed_Date': last_date,
            'Envelope_Buy_Price': str(round(float(rec_buy_price), 2)) if rec_buy_price is not None and rec_buy_price != '' else '',
            'Envelope_Sell_Price': str(round(float(rec_sell_price), 2)) if rec_sell_price is not None and rec_sell_price != '' else '',
            'Envelope_Buy_Date': rec_buy_date,
            'Envelope_Sell_Date': rec_sell_date,
            'Pct_Buy_From_CMP': pct_buy_cmp,
            'Pct_From_52W_High': str(round(df.iloc[-1]['pct_from_52wk_high'], 2)),
            'Pct_From_3Yr_High': str(round(df.iloc[-1]['pct_from_3yr_high'], 2)),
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
    # Strictly use cache. force_refresh only controls the skip logic above.
    df = stockname(ticker, 1440, 2000, allow_fetch=False)
    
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
    
    # min_periods=252 to ensure we have a full year of data before starting signals
    # This prevents the "narrow window" noise at the very start of history.
    df['roll_min_18m'] = df['low'].rolling(window='548D', min_periods=252).min()
    df['roll_max_18m'] = df['high'].rolling(window='548D', min_periods=252).max()
    
    # 52 Week High calc for Dashboard
    df['52_week_high'] = df['high'].rolling(window=252, min_periods=1).max() # Not time based? 252 candles approx 1 year
    # Ensure consistency with time based? 
    # For now, rolling(252) candles is standard approximation.
    df['pct_from_52wk_high'] = ((df['close'] - df['52_week_high']) / df['52_week_high']) * 100
    df['18m_high_ctx'] = df['high'].rolling(window=378, min_periods=1).max()
    df['3yr_high'] = df['high'].rolling(window=756, min_periods=1).max()
    df['200_dma'] = df['close'].rolling(window=200, min_periods=1).mean()
    df['pct_from_3yr_high'] = ((df['close'] - df['3yr_high']) / df['3yr_high']) * 100
    
    # Shift by 1 so that at row 'i', we compare with stats of i-1 backwards
    # However, 'rolling(closed='left')' is not standard in pandas old versions? 
    # Standard rolling includes current row. So we shift the RESULT by 1.
    df['prev_low_18m'] = df['roll_min_18m'].shift(1)
    df['prev_high_18m'] = df['roll_max_18m'].shift(1)
    
    # Logic Targets
    df['buy_target'] = df['prev_low_18m'] * 1.05
    df['sell_target'] = df['prev_high_18m'] * 0.95
    
    # --- 3. Determine Start Point (Resume or New) ---
    # simulation start will be set after loading data
    start_date = None 
    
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
                # Find last processed date
                max_low = ticker_hist['Low Found Date'].max()
                max_high = ticker_hist['High Found Date'].max()
                if pd.isna(max_high): max_high = pd.Timestamp.min
                if pd.isna(max_low): max_low = pd.Timestamp.min
                last_processed_date = max(max_high, max_low)
                
                if not force_refresh and last_processed_date != pd.Timestamp.min:
                     start_date = last_processed_date + pd.Timedelta(days=1)

                # Check Last Record for open trade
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
            
    if force_refresh or start_date is None:
        start_date = df.index[0]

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
        
        # Check if valid rolling data exists (supports the 252-day warm-up)
        if pd.isna(row['prev_low_18m']) or pd.isna(row['prev_high_18m']):
            continue
            
        # SAFETY: If we loaded an open trade from the FUTURE but are now scanning the PAST
        # (happens on force refresh), reset the trade state to avoid pairing past highs with future lows.
        if in_trade and last_low_entry and last_low_entry['Low Found Date'] > date:
            in_trade = False
            last_low_entry = None
            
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
                    'Low Found Price': row['low'], # Using Low as per instructions
                    'Pct_From_18M_High': round(((row['low'] - row['18m_high_ctx']) / row['18m_high_ctx']) * 100, 2),
                    'Pct_From_3Y_High': round(((row['low'] - row['3yr_high']) / row['3yr_high']) * 100, 2),
                    'Pct_From_200_DMA': round(((row['low'] - row['200_dma']) / row['200_dma']) * 100, 2) if row['200_dma'] > 0 else 0
                }
                
                # Create partial record
                # We defer writing to history until loop ends (or batch) - but we must handle "pending" in file
                # If this is a historical catch, run till end.

        else:
            # In Trade: Look for High (Sell Signal)
            # Condition: High >= Today's 18m High * 0.95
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
                    'Gain %': round(gain_pct, 2),
                    'Signal Type': 'SELL',
                    'Pct_From_18M_High': last_low_entry.get('Pct_From_18M_High'),
                    'Pct_From_3Y_High': last_low_entry.get('Pct_From_3Y_High'),
                    'Pct_From_200_DMA': last_low_entry.get('Pct_From_200_DMA')
                }
                new_rows.append(full_record)
                
                in_trade = False
                last_low_entry = None
                
                     
    # --- 5. Save History ---
    with csv_lock:
        all_history = pd.DataFrame()
        if os.path.exists(HL_HIST_FILE):
            all_history = pd.read_csv(HL_HIST_FILE)
            
        # Append completed
        if new_rows:
            new_df = pd.DataFrame(new_rows)
            all_history = pd.concat([all_history, new_df], ignore_index=True)
            
        # Handle Incomplete
        if not all_history.empty:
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
                'Gain %': None,
                'Signal Type': 'BUY',
                'Pct_From_18M_High': last_low_entry.get('Pct_From_18M_High'),
                'Pct_From_3Y_High': last_low_entry.get('Pct_From_3Y_High'),
                'Pct_From_200_DMA': last_low_entry.get('Pct_From_200_DMA')
            }
            open_record_df = pd.DataFrame([open_record])
            if all_history.empty:
                all_history = open_record_df
            else:
                all_history = pd.concat([all_history, open_record_df.dropna(axis=1, how='all')], ignore_index=True)
            
        all_history.to_csv(HL_HIST_FILE, index=False)
    
    # --- 6. Update Recommendations ---
    
    # Calculate Signal Independent of Trade State (Last Candle)
    last_row = df_sim.iloc[-1]
    last_date = df_sim.index[-1] # Explicitly define last_date
    
    # --- 6. Update Recommendations ---
    
    last_row = df_sim.iloc[-1]
    last_date = df_sim.index[-1].strftime('%Y-%m-%d')
    today_str = pd.Timestamp.now().strftime('%Y-%m-%d')
    
    latest_signal = "HOLD"
    latest_price_buy = None
    latest_price_sell = None
    
    # Determine latest_signal from the last record in history file
    if not all_history.empty:
        ticker_hist = all_history[all_history['Ticker'] == ticker]
        if not ticker_hist.empty:
            # Sort explicitly in case of mixed orders, though it's usually chronological
            ticker_hist = ticker_hist.sort_values('Low Found Date')
            last_hist_rec = ticker_hist.iloc[-1]
            
            sig = str(last_hist_rec.get('Signal Type', 'HOLD')).upper().strip()
            if sig == 'BUY':
                latest_signal = 'BUY'
                latest_price_buy = last_hist_rec.get('Low Found Price')
            elif sig == 'SELL':
                latest_signal = 'SELL'
                latest_price_buy = last_hist_rec.get('Low Found Price')
                latest_price_sell = last_hist_rec.get('High Found Price')
            elif sig == 'MANUAL':
                # Preserve manual signals if they happen to be the last 
                latest_signal = 'SELL' if pd.notna(last_hist_rec.get('High Found Price')) and str(last_hist_rec.get('High Found Price')).strip() not in ['', 'nan', 'None', 'NA'] else 'BUY'
                latest_price_buy = last_hist_rec.get('Low Found Price')
                latest_price_sell = last_hist_rec.get('High Found Price')
    # Calculate additional metrics for the dashboard
    hl_low_date = ''
    hl_pct_from_low = ''
    hl_low_price = ''
    hl_high_date = ''
    hl_high_price = ''

    if not all_history.empty and 'ticker_hist' in locals() and not ticker_hist.empty:
        low_val = last_hist_rec.get('Low Found Date')
        if pd.notna(low_val) and str(low_val).strip() not in ['nan', 'None', 'NA']:
             if hasattr(low_val, 'date'):
                 hl_low_date = str(low_val.date())
             else:
                 hl_low_date = str(low_val).split(" ")[0]
        
        low_price = last_hist_rec.get('Low Found Price')
        if pd.notna(low_price) and str(low_price).strip() not in ['nan', 'None', 'NA']:
             lpf = float(low_price)
             hl_low_price = str(round(lpf, 2))
             try:
                 hl_pct_from_low = str(round(((df_sim.iloc[-1]['close'] - lpf) / lpf) * 100, 2)) + "%"
             except: pass
             
        hd_val = last_hist_rec.get('High Found Date')
        if pd.notna(hd_val) and str(hd_val).strip() not in ['nan', 'None', 'NA']:
             if hasattr(hd_val, 'date'):
                 hl_high_date = str(hd_val.date())
             else:
                 hl_high_date = str(hd_val).split(" ")[0]
                 
        hp_val = last_hist_rec.get('High Found Price')
        if pd.notna(hp_val) and str(hp_val).strip() not in ['nan', 'None', 'NA']:
             hl_high_price = str(round(float(hp_val), 2))
             
    # Calculate Dynamic Target Price (Current 18m High * 0.95)
    current_target_price = round(df_sim.iloc[-1]['sell_target'], 2)
    current_pct_from_target = round(((current_target_price - df_sim.iloc[-1]['close']) / df_sim.iloc[-1]['close']) * 100, 2)
    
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
            'Pct_From_3Yr_High': str(round(df.iloc[-1]['pct_from_3yr_high'], 2)),
            'HL_Low_Found_Date': hl_low_date,
            'HL_Low_Found_Price': hl_low_price,
            'HL_High_Found_Date': hl_high_date,
            'HL_High_Found_Price': hl_high_price,
            'HL_Pct_From_Low': hl_pct_from_low,
            'HighLow_Target_Price': str(current_target_price),
            'Pct_low_From_CMP': hl_pct_from_low, # Alias for dashboard consistency
            'Pct_high_From_CMP': str(current_pct_from_target) + "%",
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
                'Envelope_Last_Processed_Date': res['last_date'].strftime('%Y-%m-%d') if hasattr(res['last_date'], 'strftime') else res['last_date'],
                'Envelope_Buy_Price': str(round(float(res.get('latest_price_buy')), 2)) if res.get('latest_price_buy') is not None and res.get('latest_price_buy') != '' else '',
                'Envelope_Sell_Price': str(round(float(res.get('latest_price_sell')), 2)) if res.get('latest_price_sell') is not None and res.get('latest_price_sell') != '' else '',
                'Envelope_Buy_Date': res.get('latest_buy_date'),
                'Envelope_Sell_Date': res.get('latest_sell_date'),
                'Pct_Buy_From_CMP': res.get('pct_buy_cmp'),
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


def Super_Strategy(ticker, verbose=False, force_refresh=False):
    global SUPER_STRATEGY_HISTORY_CACHE
    """
    Super Strategy (20% Rally):
    - Detects rallies of consecutive green candles (close > open)
    - Rally Start Price (RS) = LOW of the first green candle
    - Valid rally: (HIGH of last green candle - RS) / RS >= 20%
    - Buy when any future candle's low <= RS (after rally ends)
    - Target = HIGH of last green candle (Rally High)
    - Sell when high >= Target
    - Different rallies' trades CAN coexist simultaneously
    - Resume from Super_Last_Processed_Date - 8 days
    """
    import pandas as pd
    import os
    from datetime import timedelta

    CACHE_DIR = "cached_results"
    REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
    SUPER_HIST_FILE = os.path.join(CACHE_DIR, "super_strategy_history.csv")
    # STRATEGY_START will be set dynamic from cache

    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)

    now = pd.Timestamp.now()
    today_str = now.strftime('%Y-%m-%d')

    # --- 1. Fetch Data ---
    # Fetch Data - use 2000 to cover full history
    df = stockname(ticker, 1440, 2000, allow_fetch=False)
    if df is None or df.empty:
        if verbose: print(f"{ticker}: No data.")
        return
        
    STRATEGY_START = df.index[0]

    if not isinstance(df.index, pd.DatetimeIndex):
        if 'date' in df.columns:
            df.set_index(pd.to_datetime(df['date']), inplace=True)
        elif 'timestamp' in df.columns:
            df.set_index(pd.to_datetime(df['timestamp']), inplace=True)

    df.sort_index(inplace=True)
    df.columns = [c.lower() for c in df.columns]

    # --- 2. Determine Resume Date ---
    last_processed = None
    try:
        if os.path.exists(REC_FILE):
            rec_df_chk = pd.read_csv(REC_FILE, dtype=str)
            ticker_rec = rec_df_chk[rec_df_chk['Ticker'] == ticker]
            if not ticker_rec.empty and 'Super_Last_Processed_Date' in ticker_rec.columns:
                val = ticker_rec.iloc[0].get('Super_Last_Processed_Date', '')
                if val and str(val).strip() not in ('', 'nan', 'None'):
                    last_processed = pd.to_datetime(val)
    except Exception:
        pass

    # Scan start for rally detection: incremental if possible
    if not force_refresh and last_processed:
        scan_start = last_processed - pd.Timedelta(days=20)
        if scan_start < STRATEGY_START:
            scan_start = STRATEGY_START
    else:
        scan_start = STRATEGY_START

    if not all(c in df.columns for c in ['open', 'high', 'low', 'close']):
        if verbose: print(f"{ticker}: Missing OHLC columns.")
        return

    # 52-week high for dashboard column
    df['52_week_high'] = df['high'].rolling(window=252, min_periods=1).max()
    df['pct_from_52wk_high'] = ((df['close'] - df['52_week_high']) / df['52_week_high']) * 100
    df['18m_high'] = df['high'].rolling(window=378, min_periods=1).max()
    df['3yr_high'] = df['high'].rolling(window=756, min_periods=1).max()
    df['pct_from_3yr_high'] = ((df['close'] - df['3yr_high']) / df['3yr_high']) * 100
    
    # NEW: Calculate 200 DMA (SMA) for buy filter
    df['sma_200'] = df['close'].rolling(window=200, min_periods=1).mean()

    latest_pct_52w = round(df.iloc[-1]['pct_from_52wk_high'], 2) if not df.empty else None
    latest_pct_3yr = round(df.iloc[-1]['pct_from_3yr_high'], 2) if not df.empty else None

    # --- 3. Load Existing History ---
    with csv_lock:
        if SUPER_STRATEGY_HISTORY_CACHE is None:
            if os.path.exists(SUPER_HIST_FILE):
                try:
                    df_h = pd.read_csv(SUPER_HIST_FILE)
                    df_h['Rally_Start_Date'] = pd.to_datetime(df_h['Rally_Start_Date'], format='mixed')
                    df_h['Buy_Date'] = pd.to_datetime(df_h['Buy_Date'], format='mixed', errors='coerce')
                    df_h['Sell_Date'] = pd.to_datetime(df_h['Sell_Date'], format='mixed', errors='coerce')
                    SUPER_STRATEGY_HISTORY_CACHE = df_h
                except Exception as e:
                    if verbose: print(f"Error loading super history: {e}")
                    SUPER_STRATEGY_HISTORY_CACHE = pd.DataFrame()
            else:
                SUPER_STRATEGY_HISTORY_CACHE = pd.DataFrame()
        
        hist_df = SUPER_STRATEGY_HISTORY_CACHE

    ticker_hist = hist_df[hist_df['Ticker'] == ticker].copy() if not hist_df.empty else pd.DataFrame()

    # Known rally start dates for this ticker
    known_rally_dates = set()
    if not ticker_hist.empty:
        known_rally_dates = set(ticker_hist['Rally_Start_Date'].dropna())

    # Open trades (buy found, sell not yet)
    open_trades_hist = ticker_hist[ticker_hist['Sell_Date'].isna() & ticker_hist['Buy_Date'].notna()] if not ticker_hist.empty else pd.DataFrame()

    # --- 4. Rally Detection (scan full history from STRATEGY_START) ---
    df_scan = df[df.index >= scan_start].copy()

    rallies = []  # list of dicts
    in_rally = False
    rally_start_date = None
    rs_price = None          # Low of first green candle
    last_green_date = None
    last_green_high = None

    for date, row in df_scan.iterrows():
        is_green = row['close'] > row['open']

        if is_green:
            if not in_rally:
                # Start new rally
                rally_start_date = date
                rs_price = row['low']
                in_rally = True
            # Always update last green candle
            last_green_date = date
            last_green_high = row['high']
        else:
            # Red candle ends the streak
            if in_rally:
                # Check if 20%+ move
                pct = (last_green_high - rs_price) / rs_price * 100 if rs_price and rs_price > 0 else 0
                if pct >= 20.0:
                    # Verify RS Low is below 200 DMA at Rally Start
                    sma_at_start = df.loc[rally_start_date, 'sma_200'] if rally_start_date in df.index else None
                    if sma_at_start is not None and not pd.isna(sma_at_start) and rs_price < sma_at_start:
                        rallies.append({
                            'Rally_Start_Date': rally_start_date,
                            'Rally_End_Date': last_green_date,
                            'Rally_Start_Price': round(rs_price, 4),
                            'Rally_High': round(last_green_high, 4),
                            'Rally_Pct': round(pct, 2)
                        })
            in_rally = False
            rally_start_date = None
            rs_price = None
            last_green_date = None
            last_green_high = None

    # Handle rally still open at end of data (not ended by red candle yet) — skip, not complete

    if verbose:
        print(f"{ticker}: {len(rallies)} valid rallies detected since {scan_start.date()}")

    # --- 5. Process Rallies → Buy & Sell ---
    new_entries = []        # new rows to add
    updated_rows = []       # (Rally_Start_Date, sell_date, sell_price, gain_pct, days_held)

    # --- 5.1 Process Old Open Trades ---
    # This ensure we catch SELL signals for older rallies that were skipped in incremental mode
    current_rally_starts = [r['Rally_Start_Date'] for r in rallies]
    if not open_trades_hist.empty:
        for _, row_open in open_trades_hist.iterrows():
            r_start = row_open['Rally_Start_Date']
            if r_start in current_rally_starts:
                continue
                
            # Re-check sell trigger from buy date onward
            target = float(row_open['Target_Price'])
            buy_dt = row_open['Buy_Date']
            future_df = df[df.index > buy_dt]
            sell_mask = future_df['high'] >= target
            if sell_mask.any():
                sell_date = sell_mask.idxmax()
                buy_price = float(row_open['Buy_Price'])
                gain = (target - buy_price) / buy_price * 100
                days = (sell_date - buy_dt).days
                updated_rows.append((r_start, sell_date, round(target, 4), round(gain, 2), days))

    for rally in rallies:
        r_start = rally['Rally_Start_Date']
        r_end = rally['Rally_End_Date']
        rs = rally['Rally_Start_Price']
        target = rally['Rally_High']
        rally_pct = rally['Rally_Pct']

        # Check if rally already known
        if r_start in known_rally_dates:
            # Check if it has an open trade needing sell update
            existing_row = ticker_hist[ticker_hist['Rally_Start_Date'] == r_start]
            if not existing_row.empty:
                sell_filled = pd.notna(existing_row.iloc[0]['Sell_Date'])
                buy_filled = pd.notna(existing_row.iloc[0]['Buy_Date'])

                if buy_filled and not sell_filled:
                    # Re-check sell trigger from buy date onward
                    buy_dt = existing_row.iloc[0]['Buy_Date']
                    future_df = df[df.index > buy_dt]
                    sell_mask = future_df['high'] >= target
                    if sell_mask.any():
                        sell_date = sell_mask.idxmax()
                        buy_price = float(existing_row.iloc[0]['Buy_Price'])
                        gain = (target - buy_price) / buy_price * 100
                        days = (sell_date - buy_dt).days
                        updated_rows.append((r_start, sell_date, round(target, 4), round(gain, 2), days))
            continue

        # New rally — check for buy trigger (after rally ends / red candle)
        future_df = df[df.index > r_end]
        if future_df.empty:
            continue

        # Find first candle where low <= RS
        buy_mask = future_df['low'] <= rs
        if not buy_mask.any():
            # Buy never triggered yet — rally detected but no entry
            continue

        buy_date = buy_mask.idxmax()
        buy_price = rs  # Buy at RS

        # Check for sell trigger from buy date onward
        future_sell_df = df[df.index > buy_date]
        sell_date_val = None
        sell_price_val = None
        gain_pct = None
        days_held = -1

        sell_mask = future_sell_df['high'] >= target
        if sell_mask.any():
            sell_date_val = sell_mask.idxmax()
            sell_price_val = round(target, 4)
            gain_pct = round((target - buy_price) / buy_price * 100, 2)
            days_held = (sell_date_val - buy_date).days

        new_entries.append({
            'Ticker': ticker,
            'Rally_Start_Date': r_start,
            'Rally_End_Date': r_end,
            'Rally_Start_Price': rs,
            'Rally_High': target,
            'Rally_Pct': rally_pct,
            'Buy_Date': buy_date,
            'Buy_Price': round(buy_price, 4),
            'Target_Price': round(target, 4),
            'Sell_Date': sell_date_val,
            'Sell_Price': sell_price_val,
            'Gain_Pct': gain_pct,
            'Days_Held': days_held,
            'Pct_From_18M_High': round(((buy_price - df.loc[buy_date, '18m_high']) / df.loc[buy_date, '18m_high']) * 100, 2),
            'Pct_From_3Y_High': round(((buy_price - df.loc[buy_date, '3yr_high']) / df.loc[buy_date, '3yr_high']) * 100, 2)
        })

    # --- 6. Save History ---
    if new_entries or updated_rows:
        with csv_lock:
            # Reload fresh if cache is stale or missing (though unlikely in this flow)
            if SUPER_STRATEGY_HISTORY_CACHE is None:
                if os.path.exists(SUPER_HIST_FILE):
                    try:
                        SUPER_STRATEGY_HISTORY_CACHE = pd.read_csv(SUPER_HIST_FILE)
                        SUPER_STRATEGY_HISTORY_CACHE['Rally_Start_Date'] = pd.to_datetime(SUPER_STRATEGY_HISTORY_CACHE['Rally_Start_Date'], format='mixed')
                        SUPER_STRATEGY_HISTORY_CACHE['Buy_Date'] = pd.to_datetime(SUPER_STRATEGY_HISTORY_CACHE['Buy_Date'], format='mixed', errors='coerce')
                        SUPER_STRATEGY_HISTORY_CACHE['Sell_Date'] = pd.to_datetime(SUPER_STRATEGY_HISTORY_CACHE['Sell_Date'], format='mixed', errors='coerce')
                    except Exception:
                        SUPER_STRATEGY_HISTORY_CACHE = pd.DataFrame()
                else:
                    SUPER_STRATEGY_HISTORY_CACHE = pd.DataFrame()

            # Apply updates directly to the cache
            for (r_start, s_date, s_price, g_pct, d_held) in updated_rows:
                mask = (SUPER_STRATEGY_HISTORY_CACHE['Ticker'] == ticker) & (SUPER_STRATEGY_HISTORY_CACHE['Rally_Start_Date'] == r_start)
                if mask.any():
                    idx = SUPER_STRATEGY_HISTORY_CACHE[mask].index[0]
                    SUPER_STRATEGY_HISTORY_CACHE.at[idx, 'Sell_Date'] = s_date
                    SUPER_STRATEGY_HISTORY_CACHE.at[idx, 'Sell_Price'] = s_price
                    SUPER_STRATEGY_HISTORY_CACHE.at[idx, 'Gain_Pct'] = g_pct
                    SUPER_STRATEGY_HISTORY_CACHE.at[idx, 'Days_Held'] = d_held

            # Append new entries to the cache
            if new_entries:
                new_df = pd.DataFrame(new_entries)
                if SUPER_STRATEGY_HISTORY_CACHE.empty:
                    SUPER_STRATEGY_HISTORY_CACHE = new_df
                else:
                    SUPER_STRATEGY_HISTORY_CACHE = pd.concat([SUPER_STRATEGY_HISTORY_CACHE, new_df], ignore_index=True)

            # Write cache back to disk
            try:
                SUPER_STRATEGY_HISTORY_CACHE.to_csv(SUPER_HIST_FILE, index=False)
            except Exception as e:
                if verbose: print(f"Error saving super history: {e}")

    # --- 7. Determine Current Signal for recommendations.csv ---
    # Reload fresh history for this ticker
    super_signal = ''
    super_rs_price = ''
    super_target = ''
    super_possible_gain = ''
    super_rally_start_date = ''
    super_buy_date = ''
    super_sell_date = ''

    try:
        if os.path.exists(SUPER_HIST_FILE):
            h = pd.read_csv(SUPER_HIST_FILE)
            h = h[h['Ticker'] == ticker]
            h['Buy_Date'] = pd.to_datetime(h['Buy_Date'], format='mixed', errors='coerce')
            h['Sell_Date'] = pd.to_datetime(h['Sell_Date'], format='mixed', errors='coerce')

            # Open trades (buy filled, sell not)
            open_mask = h['Buy_Date'].notna() & h['Sell_Date'].isna()
            # Most recently closed trade
            closed_mask = h['Buy_Date'].notna() & h['Sell_Date'].notna()

            if open_mask.any():
                super_signal = 'BUY'
                # Show the most recent open trade's RS and target
                open_rows = h[open_mask].sort_values('Buy_Date', ascending=False)
                row0 = open_rows.iloc[0]
                super_rs_price = str(row0['Buy_Price'])
                super_target = str(row0['Target_Price'])
                super_rally_start_date = str(row0['Rally_Start_Date'])
                super_buy_date = str(row0['Buy_Date'])
                rs_val = float(row0['Buy_Price'])
                tgt_val = float(row0['Target_Price'])
                super_possible_gain = str(round((tgt_val - rs_val) / rs_val * 100, 2))
            elif closed_mask.any():
                latest_closed = h[closed_mask].sort_values('Sell_Date', ascending=False).iloc[0]
                super_signal = 'SELL'
                super_rs_price = str(latest_closed['Buy_Price'])
                super_target = str(latest_closed['Target_Price'])
                super_rally_start_date = str(latest_closed['Rally_Start_Date'])
                super_buy_date = str(latest_closed['Buy_Date'])
                super_sell_date = str(latest_closed['Sell_Date']).split(' ')[0] if pd.notna(latest_closed['Sell_Date']) else ''
                rs_v = float(latest_closed['Buy_Price'])
                tgt_v = float(latest_closed['Target_Price'])
                super_possible_gain = str(round((tgt_v - rs_v) / rs_v * 100, 2))
    except Exception as e:
        if verbose: print(f"Signal compute error: {e}")

    # --- 8. Update recommendations.csv ---
    last_date_str = df.index[-1].strftime('%Y-%m-%d') if not df.empty else today_str

    rec_entry = {
        'Ticker': ticker,
        'Super_Signal': super_signal,
        'Super_RS_Price': super_rs_price,
        'Super_Target_Price': super_target,
        'Super_Rally_Start_Date': super_rally_start_date,
        'Super_Buy_Date': super_buy_date,
        'Super_Sell_Date': super_sell_date,
        'Super_Possible_Gain_Pct': super_possible_gain,
        'Super_Pct_from_52W_High': str(latest_pct_52w) if latest_pct_52w is not None else '',
        'Super_Pct_from_3Yr_High': str(latest_pct_3yr) if latest_pct_3yr is not None else '',
        'Super_Last_Processed_Date': last_date_str,
        'Super_Run_Date': today_str,
    }

    with csv_lock:
        rec_df = pd.DataFrame()
        if os.path.exists(REC_FILE):
            rec_df = pd.read_csv(REC_FILE, dtype=str)
        if rec_df.empty:
            rec_df = pd.DataFrame(columns=['Ticker'])
        if 'Ticker' not in rec_df.columns:
            rec_df['Ticker'] = ''

        idx = rec_df[rec_df['Ticker'] == ticker].index
        if not idx.empty:
            for key, val in rec_entry.items():
                rec_df.at[idx[0], key] = str(val) if val is not None else ''
        else:
            rec_df = pd.concat([rec_df, pd.DataFrame([rec_entry]).astype(str)], ignore_index=True)

        rec_df.to_csv(REC_FILE, index=False)

    if verbose:
        print(f"Super Strategy {ticker}: Signal={super_signal}, RS={super_rs_price}, Target={super_target}")

def process_ticker_batch(ticker, force_refresh=False):
    """
    Executes a batch of strategies for a single ticker. 
    Ideal for parallel execution via ThreadPoolExecutor.
    """
    try:
        # Run the strategies in sequence for this ticker
        # (The parallelism happens ACROSS tickers)
        Super_Strategy(ticker, verbose=False, force_refresh=force_refresh)
        RSI20_Strategy(ticker, verbose=False, force_refresh=force_refresh)
        BB_Strategy(ticker, verbose=False, force_refresh=force_refresh)
        return ticker, True
    except Exception as e:
        print(f"Error processing batch for {ticker}: {e}")
        return ticker, False

def run_parallel_super(tickers, workers=8, force_refresh=False, progress_callback=None):
    """
    Runs a batch of strategies on a list of tickers in parallel.
    """
    import concurrent.futures
    total = len(tickers)
    completed_count = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(process_ticker_batch, ticker, force_refresh): ticker for ticker in tickers}
        for future in concurrent.futures.as_completed(futures):
            ticker = futures[future]
            completed_count += 1
            if progress_callback:
                progress_callback(completed_count, total)
            try:
                future.result()
            except Exception as e:
                print(f"Error in batch for {ticker}: {e}")

    print(f"Parallel Batch: Completed {completed_count}/{total} tickers.")


def RSI20_Strategy(ticker, verbose=True, force_refresh=False):
    """
    RSI-20 Strategy Logic (Full History Scan):
    - Prerequisite: 1.5-Year High (378 days)
    - Prerequisite: RSI(14) < 20
    - Trend Correction: Drop from 1.5Y High (LC: 25%, MC: 30%, SC: 35%)
    - Target: 5% gain
    """
    import pandas as pd
    import os
    import pandas_ta as ta
    from datetime import datetime

    CACHE_DIR = "cached_results"
    REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
    RSI20_HIST_FILE = os.path.join(CACHE_DIR, "rsi_20_history.csv")
    
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)

    now = pd.Timestamp.now()
    today_str = now.strftime('%Y-%m-%d')

    # --- 1. Fetch Data ---
    df = stockname(ticker, 1440, 2000, allow_fetch=False)
    if df is None or df.empty:
        if verbose: print(f"{ticker}: No data.")
        return

    if not isinstance(df.index, pd.DatetimeIndex):
        if 'date' in df.columns:
            df.set_index(pd.to_datetime(df['date']), inplace=True)
        elif 'timestamp' in df.columns:
            df.set_index(pd.to_datetime(df['timestamp']), inplace=True)

    df.sort_index(inplace=True)
    df.columns = [c.lower() for c in df.columns]

    # --- 2. Calculate Indicators ---
    df['high_1_5y'] = df['high'].rolling(window=378, min_periods=1).max()
    df['3yr_high'] = df['high'].rolling(window=756, min_periods=1).max()
    df['200_dma'] = df['close'].rolling(window=200, min_periods=1).mean()
    df['dist_from_high'] = ((df['close'] - df['high_1_5y']) / df['high_1_5y']) * 100
    df['rsi_14'] = ta.rsi(df['close'], length=14)

    # --- 3. Get Metadata ---
    ticker_clean = ticker.replace("NSE:", "").replace("-EQ", "").strip()
    mcap = "MC" # Default
    metadata = get_scrips_metadata()
    if ticker_clean in metadata:
        mcap = metadata[ticker_clean]

    thresholds = {"LC": -25.0, "MC": -30.0, "SC": -35.0}
    required_drop = thresholds.get(mcap, -30.0)

    # --- 4. Load History ---
    with csv_lock:
        if os.path.exists(RSI20_HIST_FILE):
            hist_all = pd.read_csv(RSI20_HIST_FILE)
            hist_all['Buy_Date'] = pd.to_datetime(hist_all['Buy_Date'], format='mixed', errors='coerce')
            hist_all['Sell_Date'] = pd.to_datetime(hist_all['Sell_Date'], format='mixed', errors='coerce')
        else:
            hist_all = pd.DataFrame(columns=['Ticker', 'Buy_Date', 'Sell_Date', 'Buy_Price', 'Target_Price', 'RSI_at_Buy', 'Dist_from_High_at_Buy', 'Gain_Pct', 'Days_Held', 'Cap_Type'])

    ticker_hist = hist_all[hist_all['Ticker'] == ticker].sort_values('Buy_Date')
    
    in_trade = False
    scanner_start_dt = df.index[0]
    open_trade_data = None

    if not force_refresh and not ticker_hist.empty:
        last_rec = ticker_hist.iloc[-1]
        if pd.isna(last_rec['Sell_Date']):
            in_trade = True
            open_trade_data = {
                'Buy_Date': last_rec['Buy_Date'],
                'Buy_Price': float(last_rec['Buy_Price']),
                'Target_Price': float(last_rec['Target_Price'])
            }
            scanner_start_dt = last_rec['Buy_Date'] 
        else:
            scanner_start_dt = last_rec['Sell_Date']

    df_scan = df[df.index >= scanner_start_dt].copy()
    
    new_entries = []
    
    # --- 5. Scan Loop ---
    for dt, row in df_scan.iterrows():
        if pd.isna(row['rsi_14']) or pd.isna(row['dist_from_high']):
            continue

        if not in_trade:
            if row['dist_from_high'] <= required_drop and row['rsi_14'] < 20 and row['rsi_14'] > 0:
                if dt <= scanner_start_dt: continue
                in_trade = True
                open_trade_data = {
                    'Buy_Date': dt,
                    'Buy_Price': round(row['close'], 4),
                    'Target_Price': round(row['close'] * 1.05, 4),
                    'RSI_at_Buy': round(row['rsi_14'], 2),
                    'Dist_from_High_at_Buy': round(row['dist_from_high'], 2)
                }
                new_entries.append({
                    'Ticker': ticker, 'Buy_Date': dt.strftime('%Y-%m-%d'),
                    'Buy_Price': open_trade_data['Buy_Price'], 'Target_Price': open_trade_data['Target_Price'],
                    'RSI_at_Buy': open_trade_data['RSI_at_Buy'], 'Dist_from_High_at_Buy': open_trade_data['Dist_from_High_at_Buy'],
                    'Cap_Type': mcap, 'Sell_Date': None, 'Sell_Price': None, 'Gain_Pct': None, 'Days_Held': -1,
                    'Pct_From_18M_High': round(((open_trade_data['Buy_Price'] - row['high_1_5y']) / row['high_1_5y']) * 100, 2),
                    'Pct_From_3Y_High': round(((open_trade_data['Buy_Price'] - row['3yr_high']) / row['3yr_high']) * 100, 2),
                    'Pct_From_200_DMA': round(((open_trade_data['Buy_Price'] - row['200_dma']) / row['200_dma']) * 100, 2) if row['200_dma'] > 0 else 0
                })
        else:
            if dt > open_trade_data['Buy_Date'] and row['high'] >= open_trade_data['Target_Price']:
                sell_dt = dt
                sell_px = open_trade_data['Target_Price']
                gain = round(((sell_px - open_trade_data['Buy_Price']) / open_trade_data['Buy_Price']) * 100, 2)
                days = (sell_dt - open_trade_data['Buy_Date']).days
                
                found = False
                for i in reversed(range(len(new_entries))):
                    if pd.to_datetime(new_entries[i]['Buy_Date']) == open_trade_data['Buy_Date']:
                        new_entries[i].update({'Sell_Date': sell_dt.strftime('%Y-%m-%d'), 'Sell_Price': sell_px, 'Gain_Pct': gain, 'Days_Held': days})
                        found = True; break
                
                if not found:
                    mask = (hist_all['Ticker'] == ticker) & (hist_all['Buy_Date'] == open_trade_data['Buy_Date']) & (hist_all['Sell_Date'].isna())
                    if mask.any():
                        idx = hist_all[mask].index[0]
                        hist_all.at[idx, 'Sell_Date'] = sell_dt
                        hist_all.at[idx, 'Sell_Price'] = sell_px
                        hist_all.at[idx, 'Gain_Pct'] = gain
                        hist_all.at[idx, 'Days_Held'] = days

                in_trade = False
                open_trade_data = None

    # --- 6. Save ---
    with csv_lock:
        h_to_save = pd.read_csv(RSI20_HIST_FILE) if os.path.exists(RSI20_HIST_FILE) else hist_all.copy()
        for i, row in hist_all[hist_all['Ticker'] == ticker].iterrows():
             if pd.notna(row['Sell_Date']):
                 mask = (h_to_save['Ticker'] == ticker) & (pd.to_datetime(h_to_save['Buy_Date']) == row['Buy_Date']) & (h_to_save['Sell_Date'].isna())
                 if mask.any():
                     idx = h_to_save[mask].index[0]
                     h_to_save.at[idx, 'Sell_Date'] = str(row['Sell_Date']).split(" ")[0]
                     h_to_save.at[idx, 'Sell_Price'] = row['Sell_Price']
                     h_to_save.at[idx, 'Gain_Pct'] = row['Gain_Pct']
                     h_to_save.at[idx, 'Days_Held'] = row['Days_Held']
        if new_entries:
            h_to_save = pd.concat([h_to_save, pd.DataFrame(new_entries)], ignore_index=True)
        h_to_save.to_csv(RSI20_HIST_FILE, index=False)

    # --- 7. Final Rec ---
    h_final = h_to_save[h_to_save['Ticker'] == ticker].sort_values('Buy_Date')
    latest_sig = 'HOLD'; rsi20_buy_date = ""; rsi20_buy_price = ""; rsi20_target = ""
    if not h_final.empty:
        last_row = h_final.iloc[-1]
        rsi20_buy_date = str(last_row['Buy_Date']).split(" ")[0]
        rsi20_buy_price = str(last_row['Buy_Price'])
        rsi20_target = str(last_row['Target_Price'])
        if pd.isna(last_row['Sell_Date']) or last_row['Sell_Date'] in [None, '', 'None']:
            latest_sig = 'BUY'
        elif pd.to_datetime(last_row['Sell_Date']).strftime('%Y-%m-%d') == today_str:
            latest_sig = 'SELL'

    latest_rsi = round(df.iloc[-1]['rsi_14'], 2) if not pd.isna(df.iloc[-1]['rsi_14']) else 0
    latest_dist = round(df.iloc[-1]['dist_from_high'], 2) if not pd.isna(df.iloc[-1]['dist_from_high']) else 0
    
    rec_entry = {
        'Ticker': ticker, 'RSI20_Signal': latest_sig, 'RSI20_Buy_Price': rsi20_buy_price, 'RSI20_Target': rsi20_target,
        'RSI20_RSI': str(latest_rsi), 'RSI20_Dist_High': str(latest_dist), 'RSI20_Cap_Type': mcap,
        'RSI20_Buy_Date': rsi20_buy_date, 'RSI20_Last_Processed_Date': df.index[-1].strftime('%Y-%m-%d'), 'RSI20_Run_Date': today_str
    }
    with csv_lock:
        rec_df = pd.read_csv(REC_FILE, dtype=str) if os.path.exists(REC_FILE) else pd.DataFrame(columns=['Ticker'])
        idx = rec_df[rec_df['Ticker'] == ticker].index
        if not idx.empty:
            for key, val in rec_entry.items():
                rec_df.at[idx[0], key] = str(val) if val is not None else ''
        else:
            rec_df = pd.concat([rec_df, pd.DataFrame([rec_entry]).astype(str)], ignore_index=True)
        rec_df.to_csv(REC_FILE, index=False)

    if verbose:
        print(f"RSI-20 {ticker}: Signal={latest_sig}, RSI={latest_rsi}, Drop={latest_dist}%")


def BB_Strategy(ticker, verbose=True, force_refresh=False):
    """
    Bollinger Band Strategy (200-period):
    - Window = 200, Window_dev = 2
    - Data starts from 2024-01-01
    - BUY when price reaches/crosses below the Lower Band.
    - SELL when price reaches/crosses above the Higher Band.
    - Only one open trade at a time.
    - Target: Higher Band (no SL/other targets).
    """
    import pandas as pd
    import os
    from datetime import datetime
    
    CACHE_DIR = "cached_results"
    REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
    BB_HIST_FILE = os.path.join(CACHE_DIR, "bb_strategy_history.csv")
    STRATEGY_START = pd.Timestamp("2024-01-01")
    
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)

    now = pd.Timestamp.now()
    today_str = now.strftime('%Y-%m-%d')

    # --- 1. Fetch Data ---
    # Fetch enough data to cover full history
    # Strictly use cache.
    df = stockname(ticker, 1440, 2000, allow_fetch=False)
    if df is None or df.empty:
        if verbose: print(f"{ticker}: No data.")
        return

    if not isinstance(df.index, pd.DatetimeIndex):
        if 'date' in df.columns:
            df.set_index(pd.to_datetime(df['date']), inplace=True)
        elif 'timestamp' in df.columns:
            df.set_index(pd.to_datetime(df['timestamp']), inplace=True)

    df.sort_index(inplace=True)
    df.columns = [c.lower() for c in df.columns]

    if not all(c in df.columns for c in ['open', 'high', 'low', 'close']):
        if verbose: print(f"{ticker}: Missing OHLC columns.")
        return

    # --- 2. Calculate Indicators ---
    # 52-week high for dashboard column
    df['52_week_high'] = df['high'].rolling(window=252, min_periods=1).max()
    df['pct_from_52wk_high'] = ((df['close'] - df['52_week_high']) / df['52_week_high']) * 100
    df['18m_high'] = df['high'].rolling(window=378, min_periods=1).max()
    df['3yr_high'] = df['high'].rolling(window=756, min_periods=1).max()
    df['pct_from_3yr_high'] = ((df['close'] - df['3yr_high']) / df['3yr_high']) * 100
    latest_pct_52w = round(df.iloc[-1]['pct_from_52wk_high'], 2) if not df.empty else None
    latest_pct_3yr = round(df.iloc[-1]['pct_from_3yr_high'], 2) if not df.empty else None

    # Calculate Bollinger Bands with min_periods=1
    rol_ma = df['close'].rolling(window=200, min_periods=1).mean()
    rol_std = df['close'].rolling(window=200, min_periods=1).std()
    df['bb_bbm'] = rol_ma
    df['bb_bbh'] = rol_ma + (rol_std * 2)
    df['bb_bbl'] = rol_ma - (rol_std * 2)

    STRATEGY_START = df.index[0]
    # Filter for strategy start date
    df_strategy = df[df.index >= STRATEGY_START].copy()
    if df_strategy.empty:
        if verbose: print(f"{ticker}: No data after {STRATEGY_START.date()}.")
        return

    latest_close = df_strategy.iloc[-1]['close']
    latest_upper = round(df_strategy.iloc[-1]['bb_bbh'], 2) if not pd.isna(df_strategy.iloc[-1]['bb_bbh']) else 0
    latest_lower = round(df_strategy.iloc[-1]['bb_bbl'], 2) if not pd.isna(df_strategy.iloc[-1]['bb_bbl']) else 0

    # --- 3. Load History & Manage Trades ---
    with csv_lock:
        hist_df = pd.DataFrame()
        if os.path.exists(BB_HIST_FILE):
            try:
                hist_df = pd.read_csv(BB_HIST_FILE)
                if 'Buy_Date' in hist_df.columns:
                    hist_df['Buy_Date'] = pd.to_datetime(hist_df['Buy_Date'], format='mixed', errors='coerce')
                if 'Sell_Date' in hist_df.columns:
                    hist_df['Sell_Date'] = pd.to_datetime(hist_df['Sell_Date'], format='mixed', errors='coerce')
            except Exception:
                hist_df = pd.DataFrame()

    # Ensure columns
    for col in ['Ticker', 'Buy_Date', 'Sell_Date', 'Buy_Price', 'Target_Price', 'Lower_Band_at_Buy', 'Signal Type']:
        if col not in hist_df.columns:
            hist_df[col] = pd.NA

    ticker_hist = hist_df[hist_df['Ticker'] == ticker].copy() if not hist_df.empty else pd.DataFrame()
    open_trade = ticker_hist[ticker_hist['Sell_Date'].isna()] if not ticker_hist.empty else pd.DataFrame()

    if force_refresh:
        # Clear local ticker history for the simulation to start over
        ticker_hist = pd.DataFrame()
        open_trade = pd.DataFrame()

    new_signal = ''
    buy_price_val = 0
    target_price_val = 0
    sell_found = False

    if not open_trade.empty:
        # 1. Existing Open Trade: Check for SELL condition
        buy_dt = open_trade.iloc[0]['Buy_Date']
        future_df = df_strategy[df_strategy.index > buy_dt]
        
        sell_found = False
        for dt, row in future_df.iterrows():
            if round(row['close'], 2) > round(row['bb_bbh'], 2):
                sell_date = dt
                sell_price = round(row['close'], 4)
                buy_price = float(open_trade.iloc[0]['Buy_Price'])
                gain = round(((sell_price - buy_price) / buy_price) * 100, 2)
                days = (sell_date - buy_dt).days
                
                with csv_lock:
                    h_df = pd.read_csv(BB_HIST_FILE)
                    mask = (h_df['Ticker'] == ticker) & (pd.to_datetime(h_df['Buy_Date']) == buy_dt)
                    if mask.any():
                        idx = h_df[mask].index[0]
                        h_df.at[idx, 'Sell_Date'] = sell_date.strftime('%Y-%m-%d')
                        h_df.at[idx, 'Sell_Price'] = sell_price
                        h_df.at[idx, 'Gain_Pct'] = gain
                        h_df.at[idx, 'Days_Held'] = days
                        h_df.at[idx, 'Signal Type'] = 'SELL'
                        h_df.to_csv(BB_HIST_FILE, index=False)
                
                new_signal = 'SELL'
                buy_price_val = buy_price
                target_price_val = sell_price
                sell_found = True
                break
        
        if not sell_found:
            new_signal = 'BUY'
            buy_price_val = float(open_trade.iloc[0]['Buy_Price'])
            target_price_val = latest_upper
    
    if open_trade.empty:
        # 2. No Open Trade: Search history for the NEXT BUY signal
        # Start search from last sell date or strategy start
        if not sell_found:
            last_sell_dt = STRATEGY_START
            if not ticker_hist.empty:
                closed_trades = ticker_hist[ticker_hist['Sell_Date'].notna()]
                if not closed_trades.empty:
                    last_sell_dt = pd.to_datetime(closed_trades['Sell_Date']).max()

        search_df = df_strategy[df_strategy.index > last_sell_dt]
        
        for dt, row in search_df.iterrows():
            # Condition: Close must be below the Lower Band
            if row['close'] < row['bb_bbl']:
                buy_date = dt
                buy_price = round(row['close'], 4) # Execute at close
                target_price = round(row['bb_bbh'], 2)
                
                new_entry = {
                    'Ticker': ticker,
                    'Signal Type': 'BUY',
                    'Buy_Date': buy_date.strftime('%Y-%m-%d'),
                    'Buy_Price': buy_price,
                    'Lower_Band_at_Buy': round(row['bb_bbl'], 2),
                    'Target_Price': target_price,
                    'Sell_Date': None,
                    'Sell_Price': None,
                    'Gain_Pct': None,
                    'Days_Held': -1,
                    'Pct_From_18M_High': round(((buy_price - row['18m_high']) / row['18m_high']) * 100, 2),
                    'Pct_From_3Y_High': round(((buy_price - row['3yr_high']) / row['3yr_high']) * 100, 2),
                    'Pct_From_200_DMA': round(((buy_price - row['bb_bbm']) / row['bb_bbm']) * 100, 2) if row['bb_bbm'] > 0 else 0
                }
                
                with csv_lock:
                    h_df = pd.read_csv(BB_HIST_FILE) if os.path.exists(BB_HIST_FILE) else pd.DataFrame()
                    h_df = pd.concat([h_df, pd.DataFrame([new_entry])], ignore_index=True)
                    h_df.to_csv(BB_HIST_FILE, index=False)
                
                new_signal = 'BUY'
                buy_price_val = buy_price
                target_price_val = target_price
                break

    # --- 4. Determine Persistent Signal for recommendations.csv (Super_Strategy style) ---
    bb_signal = ''
    try:
        with csv_lock:
            if os.path.exists(BB_HIST_FILE):
                h = pd.read_csv(BB_HIST_FILE)
                h = h[h['Ticker'] == ticker]
                if not h.empty:
                    h['Buy_Date'] = pd.to_datetime(h['Buy_Date'], format='mixed', errors='coerce')
                    h['Sell_Date'] = pd.to_datetime(h['Sell_Date'], format='mixed', errors='coerce')

                    # Check for open trades (BUY signal)
                    open_mask = h['Buy_Date'].notna() & h['Sell_Date'].isna()
                    # Recently closed trades (SELL signal)
                    closed_mask = h['Buy_Date'].notna() & h['Sell_Date'].notna()

                    if open_mask.any():
                        bb_signal = 'BUY'
                    elif closed_mask.any():
                        bb_signal = 'SELL'
    except Exception as e:
        if verbose: print(f"BB Signal persistence error: {e}")

    # --- 5. Update recommendations.csv ---
    last_date_str = df_strategy.index[-1].strftime('%Y-%m-%d') if not df_strategy.empty else today_str
    
    bb_buy_date = ""
    bb_sell_date = ""
    bb_buy_price = 0.0

    with csv_lock:
        if os.path.exists(BB_HIST_FILE):
            try:
                h_data = pd.read_csv(BB_HIST_FILE)
                h_data = h_data[h_data['Ticker'] == ticker]
                if not h_data.empty:
                    if bb_signal == 'BUY':
                        # Find original buy date and price from history for open trade
                        h_open = h_data[h_data['Sell_Date'].isna()]
                        if not h_open.empty:
                            row = h_open.iloc[-1]
                            bb_buy_date = str(row['Buy_Date']).split(" ")[0]
                            bb_buy_price = float(row.get('Buy_Price', 0))
                    elif bb_signal == 'SELL':
                        # Get buy date, sell date and buy price of the latest closed trade
                        h_closed = h_data[h_data['Sell_Date'].notna()].sort_values('Sell_Date')
                        if not h_closed.empty:
                            row = h_closed.iloc[-1]
                            bb_buy_date = str(row['Buy_Date']).split(" ")[0]
                            bb_sell_date = str(row['Sell_Date']).split(" ")[0]
                            bb_buy_price = float(row.get('Buy_Price', 0))
            except Exception as e:
                if verbose: print(f"Error reading BB history for stats: {e}")

    pct_buy_from_cmp = None
    if bb_buy_price > 0 and latest_close > 0:
        # Formula: ((CMP - Buy_Price) / Buy_Price) * 100
        pct_buy_from_cmp = round(((latest_close - bb_buy_price) / bb_buy_price) * 100, 2)

    rec_entry = {
        'Ticker': ticker,
        'BB_Signal': bb_signal,
        'BB_Lower (BUY)': str(latest_lower),
        'BB_Upper (SELL)': str(latest_upper),
        'BB_Buy_Date': bb_buy_date,
        'BB_Sell_Date': bb_sell_date,
        'BB_Pct_Buy_From_CMP': pct_buy_from_cmp,
        'BB_Pct_from_52W_High': latest_pct_52w,
        'BB_Pct_from_3Yr_High': latest_pct_3yr,
        'BB_Last_Processed_Date': last_date_str,
        'BB_Run_Date': today_str
    }

    with csv_lock:
        rec_df = pd.DataFrame()
        if os.path.exists(REC_FILE):
            rec_df = pd.read_csv(REC_FILE, dtype=str)
        if rec_df.empty:
            rec_df = pd.DataFrame(columns=['Ticker'])
        
        idx = rec_df[rec_df['Ticker'] == ticker].index
        if not idx.empty:
            for key, val in rec_entry.items():
                rec_df.at[idx[0], key] = str(val) if val is not None else ''
        else:
            rec_df = pd.concat([rec_df, pd.DataFrame([rec_entry]).astype(str)], ignore_index=True)
        rec_df.to_csv(REC_FILE, index=False)

    if verbose:
        print(f"BB Strategy {ticker}: Signal={new_signal}, Lower={latest_lower}, Upper={latest_upper}")



def Knoxville_Strategy(ticker, verbose=True, force_refresh=False):
    """
    Rob Booker - Knoxville Divergence Strategy:
    - look_back = 30
    - mom_period = 20
    - rsi_period = 14
    - ob = 70, os = 30
    - BULLISH KD (BUY): Price at 30-period Low, RSI < 30, and Momentum was > 0 
      somewhere in the lookback window (specifically between 5 and 30 bars ago).
    - BEARISH KD (SELL): Price at 30-period High, RSI > 70, and Momentum was < 0 
      somewhere in lookback window.
    """
    import pandas as pd
    import os
    import numpy as np
    from datetime import datetime
    
    CACHE_DIR = "cached_results"
    REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
    KV_HIST_FILE = os.path.join(CACHE_DIR, "knoxville_history.csv")
    STRATEGY_START = None
    
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)

    now = pd.Timestamp.now()
    today_str = now.strftime('%Y-%m-%d')

    # --- 1. Fetch Data ---
    # Fetch enough data for lookback + buffer
    # Strictly use cache.
    df = stockname(ticker, 1440, 2000, allow_fetch=False)
    if df is None or df.empty:
        if verbose: print(f"{ticker}: No data.")
        return

    if not isinstance(df.index, pd.DatetimeIndex):
        if 'date' in df.columns:
            df.set_index(pd.to_datetime(df['date']), inplace=True)
        elif 'timestamp' in df.columns:
            df.set_index(pd.to_datetime(df['timestamp']), inplace=True)

    df.sort_index(inplace=True)
    df.columns = [c.lower() for c in df.columns]

    if not all(c in df.columns for c in ['open', 'high', 'low', 'close']):
        if verbose: print(f"{ticker}: Missing OHLC columns.")
        return

    # --- 2. Calculate Indicators ---
    # Momentum: close - close[20]
    df['mom'] = df['close'] - df['close'].shift(20)
    
    # RSI (14)
    rsi_ind = RSIIndicator(close=df['close'], window=14)
    df['rsi'] = rsi_ind.rsi()
    
    # Highest High / Lowest Low (30) with min_periods=1
    df['hh'] = df['high'].rolling(window=30, min_periods=1).max()
    df['ll'] = df['low'].rolling(window=30, min_periods=1).min()
    
    # NEW: Long term highs for history
    df['18m_high'] = df['high'].rolling(window=378, min_periods=1).max()
    df['3yr_high'] = df['high'].rolling(window=756, min_periods=1).max()
    df['200_dma'] = df['close'].rolling(window=200, min_periods=1).mean()
    
    # Bearish/Bullish conditions
    def check_mom_neg(x):
        return (x[:-5] < 0).any()

    def check_mom_pos(x):
        return (x[:-5] > 0).any()

    df['has_mom_neg'] = df['mom'].rolling(window=31, min_periods=1).apply(lambda x: (x[:-5] < 0).any(), raw=True)
    df['has_mom_pos'] = df['mom'].rolling(window=31, min_periods=1).apply(lambda x: (x[:-5] > 0).any(), raw=True)

    df['kd_bear'] = (df['high'] == df['hh']) & (df['rsi'] > 70) & (df['has_mom_neg'] == 1.0)
    df['kd_bull'] = (df['low'] == df['ll']) & (df['rsi'] < 30) & (df['has_mom_pos'] == 1.0)

    STRATEGY_START = df.index[0]
    # Filter for strategy start
    df_strategy = df[df.index >= STRATEGY_START].copy()
    if df_strategy.empty:
        if verbose: print(f"{ticker}: No data after {STRATEGY_START.date()}.")
        return

    latest_rsi = round(df_strategy.iloc[-1]['rsi'], 2) if not pd.isna(df_strategy.iloc[-1]['rsi']) else 0
    latest_mom = round(df_strategy.iloc[-1]['mom'], 2) if not pd.isna(df_strategy.iloc[-1]['mom']) else 0

    # --- 3. Load History & Manage Trades ---
    with csv_lock:
        hist_df = pd.DataFrame()
        if os.path.exists(KV_HIST_FILE):
            try:
                hist_df = pd.read_csv(KV_HIST_FILE)
                if 'Buy_Date' in hist_df.columns:
                    hist_df['Buy_Date'] = pd.to_datetime(hist_df['Buy_Date'], format='mixed', errors='coerce')
                if 'Sell_Date' in hist_df.columns:
                    hist_df['Sell_Date'] = pd.to_datetime(hist_df['Sell_Date'], format='mixed', errors='coerce')
            except Exception:
                hist_df = pd.DataFrame()

    # Ensure columns
    cols = ['Ticker', 'Signal Type', 'Buy_Date', 'Sell_Date', 'Buy_Price', 'Sell_Price', 'Gain_Pct', 'Days_Held', 'RSI_at_Buy', 'Mom_at_Buy']
    for col in cols:
        if col not in hist_df.columns:
            hist_df[col] = pd.NA

    ticker_hist = hist_df[hist_df['Ticker'] == ticker].copy() if not hist_df.empty else pd.DataFrame()
    open_trade = ticker_hist[ticker_hist['Sell_Date'].isna()] if not ticker_hist.empty else pd.DataFrame()
    
    if force_refresh:
        ticker_hist = pd.DataFrame()
        open_trade = pd.DataFrame()

    new_signal = ''
    buy_price_val = 0
    sell_price_val = 0
    sell_found = False

    if not open_trade.empty:
        # 1. Existing Open Trade: Check for SELL condition (kd_bear)
        buy_dt = open_trade.iloc[0]['Buy_Date']
        future_df = df_strategy[df_strategy.index > buy_dt]
        
        sell_found = False
        for dt, row in future_df.iterrows():
            if row['kd_bear']:
                sell_date = dt
                sell_price = round(row['close'], 4)
                buy_price = float(open_trade.iloc[0]['Buy_Price'])
                gain = round(((sell_price - buy_price) / buy_price) * 100, 2)
                days = (sell_date - buy_dt).days
                
                with csv_lock:
                    h_df = pd.read_csv(KV_HIST_FILE)
                    mask = (h_df['Ticker'] == ticker) & (pd.to_datetime(h_df['Buy_Date']) == buy_dt)
                    if mask.any():
                        idx = h_df[mask].index[0]
                        h_df.at[idx, 'Sell_Date'] = sell_date.strftime('%Y-%m-%d')
                        h_df.at[idx, 'Sell_Price'] = sell_price
                        h_df.at[idx, 'Gain_Pct'] = gain
                        h_df.at[idx, 'Days_Held'] = days
                        h_df.at[idx, 'Signal Type'] = 'Bearish KD'
                        h_df.to_csv(KV_HIST_FILE, index=False)
                
                new_signal = 'SELL'
                sell_price_val = sell_price
                sell_found = True
                break
        
        if not sell_found:
            new_signal = 'BUY' # Keep BUY signal if trade is open
            buy_price_val = float(open_trade.iloc[0]['Buy_Price'])
    
    if open_trade.empty:
        # 2. No Open Trade: Search history for the NEXT BUY signal (kd_bull)
        if not sell_found:
            last_sell_dt = STRATEGY_START
            if not ticker_hist.empty:
                closed_trades = ticker_hist[ticker_hist['Sell_Date'].notna()]
                if not closed_trades.empty:
                    last_sell_dt = pd.to_datetime(closed_trades['Sell_Date']).max()

        search_df = df_strategy[df_strategy.index > last_sell_dt]
        
        for dt, row in search_df.iterrows():
            if row['kd_bull']:
                buy_date = dt
                buy_price = round(row['close'], 4)
                
                new_entry = {
                    'Ticker': ticker,
                    'Signal Type': 'Bullish KD',
                    'Buy_Date': buy_date.strftime('%Y-%m-%d'),
                    'Buy_Price': buy_price,
                    'RSI_at_Buy': round(row['rsi'], 2),
                    'Mom_at_Buy': round(row['mom'], 2),
                    'Sell_Date': None,
                    'Sell_Price': None,
                    'Gain_Pct': None,
                    'Days_Held': -1,
                    'Pct_From_18M_High': round(((buy_price - df.loc[buy_date, '18m_high']) / df.loc[buy_date, '18m_high']) * 100, 2),
                    'Pct_From_3Y_High': round(((buy_price - df.loc[buy_date, '3yr_high']) / df.loc[buy_date, '3yr_high']) * 100, 2),
                    'Pct_From_200_DMA': round(((buy_price - df.loc[buy_date, '200_dma']) / df.loc[buy_date, '200_dma']) * 100, 2) if df.loc[buy_date, '200_dma'] > 0 else 0
                }
                
                with csv_lock:
                    h_df = pd.read_csv(KV_HIST_FILE) if os.path.exists(KV_HIST_FILE) else pd.DataFrame()
                    h_df = pd.concat([h_df, pd.DataFrame([new_entry])], ignore_index=True)
                    h_df.to_csv(KV_HIST_FILE, index=False)
                
                new_signal = 'BUY'
                buy_price_val = buy_price
                break

    # Check if sold today
    if new_signal == '' and not ticker_hist.empty:
        ticker_hist['Sell_Date_clean'] = pd.to_datetime(ticker_hist['Sell_Date'], errors='coerce').dt.strftime('%Y-%m-%d')
        mask_sold_today = (ticker_hist['Sell_Date_clean'] == today_str)
        if mask_sold_today.any():
            new_signal = 'SELL'
            last_sell = ticker_hist[mask_sold_today].iloc[-1]
            sell_price_val = last_sell['Sell_Price']

    # --- 4. Update recommendations.csv ---
    last_date_str = df_strategy.index[-1].strftime('%Y-%m-%d') if not df_strategy.empty else today_str
    
    kv_buy_date = ""
    if new_signal == 'BUY':
        # From history
        with csv_lock:
             if os.path.exists(KV_HIST_FILE):
                 h = pd.read_csv(KV_HIST_FILE)
                 h = h[(h['Ticker'] == ticker) & h['Sell_Date'].isna()]
                 if not h.empty:
                     kv_buy_date = str(h.iloc[-1]['Buy_Date']).split(" ")[0]
    elif new_signal == 'SELL':
        with csv_lock:
             if os.path.exists(KV_HIST_FILE):
                 h = pd.read_csv(KV_HIST_FILE)
                 h = h[(h['Ticker'] == ticker) & h['Sell_Date'].notna()]
                 if not h.empty:
                     kv_buy_date = str(h.sort_values('Sell_Date').iloc[-1]['Buy_Date']).split(" ")[0]

    rec_entry = {
        'Ticker': ticker,
        'KV_Signal': new_signal,
        'KV_RSI': str(latest_rsi),
        'KV_Mom': str(latest_mom),
        'KV_Buy_Date': kv_buy_date,
        'KV_Last_Processed_Date': last_date_str,
        'KV_Run_Date': today_str
    }

    with csv_lock:
        rec_df = pd.DataFrame()
        if os.path.exists(REC_FILE):
            rec_df = pd.read_csv(REC_FILE, dtype=str)
        if rec_df.empty:
            rec_df = pd.DataFrame(columns=['Ticker'])
        
        idx = rec_df[rec_df['Ticker'] == ticker].index
        if not idx.empty:
            for key, val in rec_entry.items():
                rec_df.at[idx[0], key] = str(val) if val is not None else ''
        else:
            rec_df = pd.concat([rec_df, pd.DataFrame([rec_entry]).astype(str)], ignore_index=True)
        rec_df.to_csv(REC_FILE, index=False)

    if verbose:
        print(f"Knoxville {ticker}: Signal={new_signal}, RSI={latest_rsi}, Mom={latest_mom}")



def SMA_Strategy(ticker, verbose=True, force_refresh=False):
    """
    SMA Strategy Logic:
    - 20 SMA, 50 SMA, 200 SMA (Simple Moving Averages)
    - BUY: Close < 20 SMA < 50 SMA < 200 SMA (If Buy not already open)
    - SELL: Close > 20 SMA > 50 SMA > 200 SMA (If Buy is open)
    """
    import pandas as pd
    import os
    import pandas_ta as ta
    from datetime import datetime

    CACHE_DIR = "cached_results"
    REC_FILE = os.path.join(CACHE_DIR, "recommendations.csv")
    SMA_HIST_FILE = os.path.join(CACHE_DIR, "sma_strategy_history.csv")
    STRATEGY_START = pd.Timestamp("2024-01-01")

    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)

    now = pd.Timestamp.now()
    today_str = now.strftime('%Y-%m-%d')

    # --- 1. Skip logic ---
    if not force_refresh and os.path.exists(REC_FILE):
        try:
             rec_df_chk = pd.read_csv(REC_FILE)
             ticker_rec = rec_df_chk[rec_df_chk["Ticker"] == ticker]
             if not ticker_rec.empty:
                  run_date_val = ticker_rec.iloc[0].get("SMA_Run_Date")
                  last_proc_val = ticker_rec.iloc[0].get("SMA_Last_Processed_Date")
                  
                  run_date = pd.to_datetime(run_date_val).date() if pd.notna(run_date_val) else None
                  last_proc = pd.to_datetime(last_proc_val).date() if pd.notna(last_proc_val) else None
                  
                  if run_date == now.date():
                       if now.hour < 16:
                            if verbose: print(f"Skipping {ticker} (SMA): Already run today.")
                            return
                       elif last_proc == now.date():
                            if verbose: print(f"Skipping {ticker} (SMA): Already got todays data.")
                            return
        except: pass

    # --- 2. Fetch Data ---
    # Strictly use cache. force_refresh only controls the skip logic above.
    df = stockname(ticker, 1440, 2000, allow_fetch=False)
    if df is None or df.empty:
        if verbose: print(f"{ticker}: No data.")
        return

    if not isinstance(df.index, pd.DatetimeIndex):
        if 'date' in df.columns:
            df.set_index(pd.to_datetime(df['date']), inplace=True)
        elif 'timestamp' in df.columns:
            df.set_index(pd.to_datetime(df['timestamp']), inplace=True)

    df.sort_index(inplace=True)
    df.columns = [c.lower() for c in df.columns]

    if not all(c in df.columns for c in ['open', 'high', 'low', 'close']):
        if verbose: print(f"{ticker}: Missing OHLC columns.")
        return

    # --- 3. Calculate Indicators ---
    # Use rolling mean with min_periods=1 for SUPPORT of new stocks
    df['sma20'] = df['close'].rolling(window=20, min_periods=1).mean()
    df['sma50'] = df['close'].rolling(window=50, min_periods=1).mean()
    df['sma200'] = df['close'].rolling(window=200, min_periods=1).mean()
    
    # 52-week High for calculations
    df["52weekhigh"] = df["high"].rolling(window=252, min_periods=1).max()
    df["18m_high"] = df["high"].rolling(window=378, min_periods=1).max()
    df["3yrhigh"] = df["high"].rolling(window=756, min_periods=1).max()
    # Current pct from 3yr high (CMP-based, for dashboard display)
    _latest_pct_3yr_sma = round(
        ((df.iloc[-1]['close'] - df.iloc[-1]['3yrhigh']) / df.iloc[-1]['3yrhigh']) * 100, 2
    ) if not df.empty else None

    # --- 4. Determine Start Point ---
    # Find last activity to resume
    last_processed_date = None
    if os.path.exists(SMA_HIST_FILE):
        try:
            hist_df_chk = pd.read_csv(SMA_HIST_FILE)
            ticker_hist = hist_df_chk[hist_df_chk["Ticker"] == ticker]
            if not ticker_hist.empty:
                max_buy = pd.to_datetime(ticker_hist["Buy Date"], errors='coerce').max()
                max_sell = pd.to_datetime(ticker_hist["Sell Date"], errors='coerce').max()
                if pd.isna(max_sell): max_sell = pd.Timestamp.min
                if pd.isna(max_buy): max_buy = pd.Timestamp.min
                last_processed_date = max(max_buy, max_sell)
        except: pass

    if not force_refresh and last_processed_date and last_processed_date != pd.Timestamp.min:
        STRATEGY_START = last_processed_date + pd.Timedelta(days=1)
    else:
        STRATEGY_START = df.index[0]

    # Signals
    df['buy_signal'] = (df['close'] < df['sma20']) & (df['sma20'] < df['sma50']) & (df['sma50'] < df['sma200'])
    df['sell_signal'] = (df['close'] > df['sma20']) & (df['sma20'] > df['sma50']) & (df['sma50'] > df['sma200'])

    # Filter for strategy start
    df_strategy = df[df.index >= STRATEGY_START].copy()
    if df_strategy.empty:
        if verbose: print(f"{ticker}: No data after {STRATEGY_START.date()}.")
        return

    # --- 4. Load History & Manage Sequential Trades ---
    with csv_lock:
        hist_df = pd.DataFrame()
        if os.path.exists(SMA_HIST_FILE):
            try:
                hist_df = pd.read_csv(SMA_HIST_FILE)
            except:
                hist_df = pd.DataFrame()

    # Ensure Columns
    cols = ['Ticker', 'Signal Type', 'Buy Price', 'Sell Price', 'Buy Date', 'Sell Date', 'Days Held', 'pct_Buy_from_52week_high']
    for col in cols:
        if col not in hist_df.columns:
            hist_df[col] = pd.NA

    # We will iterate through df_strategy and maintain the trade state.
    # To avoid duplicate entries, we check if a trade with the same BUY Date already exists.
    
    # Get existing trades for this ticker to track state
    ticker_trades = hist_df[hist_df['Ticker'] == ticker].copy()
    if not ticker_trades.empty:
        ticker_trades['Buy Date'] = pd.to_datetime(ticker_trades['Buy Date'], format='mixed', errors='coerce')
        ticker_trades['Sell Date'] = pd.to_datetime(ticker_trades['Sell Date'], format='mixed', errors='coerce')
        ticker_trades = ticker_trades.sort_values('Buy Date')

    # Current state: Are we currently in an open trade?
    open_trade_row = ticker_trades[ticker_trades['Sell Date'].isna()].iloc[-1] if not ticker_trades[ticker_trades['Sell Date'].isna()].empty else None
    in_trade = open_trade_row is not None
    
    open_trade_dt = None
    open_trade_buy_price = None
    if in_trade:
        open_trade_dt = open_trade_row['Buy Date']
        open_trade_buy_price = float(open_trade_row['Buy Price'])
    
    # We will start scanning from the earliest possible date
    # However, to be efficient and correct, we scan the whole df_strategy
    # and "sync" it with the history file.
    
    for dt, row in df_strategy.iterrows():
        if not in_trade:
            # Look for BUY signal
            if row['buy_signal']:
                buy_date_str = dt.strftime('%Y-%m-%d')
                # Check if this BUY already exists in history
                exists = False
                if not ticker_trades.empty:
                    exists = (ticker_trades['Buy Date'] == dt).any()
                
                if not exists:
                    # Create NEW BUY entry
                    buy_price = round(row['close'], 2)
                    high52 = row['52weekhigh']
                    pct_52w = round((high52 - buy_price) / high52 * 100, 2) if high52 > 0 else 0
                    
                    new_entry = {
                        'Ticker': ticker,
                        'Signal Type': 'BUY',
                        'Buy Price': buy_price,
                        'Sell Price': None,
                        'Buy Date': buy_date_str,
                        'Sell Date': None,
                        'Days Held': -1,
                        'pct_Buy_from_52week_high': pct_52w,
                        'Pct_From_18M_High': round(((buy_price - row['18m_high']) / row['18m_high']) * 100, 2),
                        'Pct_From_3Y_High': round(((buy_price - row['3yrhigh']) / row['3yrhigh']) * 100, 2),
                        'Pct_From_200_DMA': round(((buy_price - row['sma200']) / row['sma200']) * 100, 2) if row['sma200'] > 0 else 0
                    }
                    with csv_lock:
                        h_df = pd.read_csv(SMA_HIST_FILE) if os.path.exists(SMA_HIST_FILE) else pd.DataFrame()
                        h_df = pd.concat([h_df, pd.DataFrame([new_entry])], ignore_index=True)
                        h_df.to_csv(SMA_HIST_FILE, index=False)
                    # Update local state to continue scanning for SELL
                    open_trade_dt = dt
                    open_trade_buy_price = buy_price
                else:
                    # Already exists, just update local state to find its SELL
                    open_trade_dt = dt
                    open_trade_buy_price = float(ticker_trades[ticker_trades['Buy Date'] == dt].iloc[0]['Buy Price'])
                
                in_trade = True
        else:
            # Currently in a trade, look for SELL signal
            # Ensure the SELL signal happens AFTER the BUY date
            if row['sell_signal'] and dt > open_trade_dt:
                sell_date_str = dt.strftime('%Y-%m-%d')
                sell_price = round(row['close'], 2)
                days = (dt - open_trade_dt).days
                
                # Update the existing row in history
                with csv_lock:
                    h_df = pd.read_csv(SMA_HIST_FILE)
                    mask = (h_df['Ticker'] == ticker) & (pd.to_datetime(h_df['Buy Date']) == open_trade_dt) & (h_df['Sell Date'].isna())
                    if mask.any():
                        idx = h_df[mask].index[0]
                        h_df.at[idx, 'Sell Date'] = sell_date_str
                        h_df.at[idx, 'Sell Price'] = sell_price
                        h_df.at[idx, 'Days Held'] = days
                        h_df.at[idx, 'Signal Type'] = 'SELL'
                        h_df.to_csv(SMA_HIST_FILE, index=False)
                
                in_trade = False

    # --- 5. Determine Current Stats for recommendations.csv ---
    sma_signal = ''
    sma_buy_price = ''
    sma_sell_price = ''
    sma_buy_date = ''
    sma_sell_date = ''
    sma_pct_buy_cmp = ''
    sma_pct_52w = ''
    
    with csv_lock:
        if os.path.exists(SMA_HIST_FILE):
             try:
                h = pd.read_csv(SMA_HIST_FILE)
                h = h[h['Ticker'] == ticker]
                if not h.empty:
                    h['Buy Date'] = pd.to_datetime(h['Buy Date'], format='mixed', errors='coerce')
                    h['Sell Date'] = pd.to_datetime(h['Sell Date'], format='mixed', errors='coerce')
                    
                    open_m = h['Buy Date'].notna() & h['Sell Date'].isna()
                    closed_m = h['Buy Date'].notna() & h['Sell Date'].notna()
                    
                    if open_m.any():
                        sma_signal = 'BUY'
                        row = h[open_m].iloc[-1]
                        sma_buy_price = str(row['Buy Price'])
                        sma_buy_date = row['Buy Date'].strftime('%Y-%m-%d')
                        sma_pct_52w = str(row['pct_Buy_from_52week_high'])
                        
                        # (CMP - BUY)/BUY * 100
                        cmp = float(df.iloc[-1]['close'])
                        b_price = float(row['Buy Price'])
                        sma_pct_buy_cmp = f"{((cmp - b_price) / b_price * 100):.2f}%"
                    elif closed_m.any():
                        sma_signal = 'SELL'
                        row = h[closed_m].sort_values('Sell Date').iloc[-1]
                        sma_buy_price = str(row['Buy Price'])
                        sma_sell_price = str(row['Sell Price'])
                        sma_buy_date = row['Buy Date'].strftime('%Y-%m-%d')
                        sma_sell_date = row['Sell Date'].strftime('%Y-%m-%d')
                        sma_pct_52w = str(row['pct_Buy_from_52week_high'])
             except: pass

    last_proc_date = df.index[-1].strftime('%Y-%m-%d')
    rec_entry = {
        'Ticker': ticker,
        'SMA_Signal': sma_signal,
        'SMA_Buy_Price': sma_buy_price,
        'SMA_Sell_Price': sma_sell_price,
        'SMA_Buy_Date': sma_buy_date,
        'SMA_Sell_Date': sma_sell_date,
        'SMA_Pct_Buy_From_CMP': sma_pct_buy_cmp,
        'SMA_Pct_from_52W_High': sma_pct_52w,
        'SMA_Pct_from_3Yr_High': str(_latest_pct_3yr_sma) if _latest_pct_3yr_sma is not None else '',
        'SMA_Last_Processed_Date': last_proc_date,
        'SMA_Run_Date': today_str
    }

    with csv_lock:
        rdf = pd.read_csv(REC_FILE, dtype=str) if os.path.exists(REC_FILE) else pd.DataFrame(columns=['Ticker'])
        idx = rdf[rdf['Ticker'] == ticker].index
        if not idx.empty:
            for k, v in rec_entry.items():
                rdf.at[idx[0], k] = str(v) if v is not None else ''
        else:
            rdf = pd.concat([rdf, pd.DataFrame([rec_entry]).astype(str)], ignore_index=True)
        rdf.to_csv(REC_FILE, index=False)

    if verbose: print(f"SMA Strategy {ticker}: Signal={sma_signal}")


if __name__ == "__main__":
    pass

