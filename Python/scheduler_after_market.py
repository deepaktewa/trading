#!/usr/bin/env python3
"""
Automated After-Market Scheduler
- Runs after 5:30 PM
- Syncs market data (stocks + indices)
- Executes all 8 trading strategies
- Sends Telegram notifications with signals
"""

from datetime import datetime, date
import sys
import os
import pandas as pd
import traceback

# Add the Python directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import notifier
import trading_recommendations as tr
import helper_angel

# Configuration
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "<your-telegram-bot-token>")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "<your-chat-id>")
MARKET_CLOSE_HOUR = 17
MARKET_CLOSE_MINUTE = 30

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(SCRIPT_DIR, "logs")
LOCK_FILE = os.path.join(SCRIPT_DIR, f"scheduler_done_{date.today()}.lock")
LOG_FILE = os.path.join(LOG_DIR, f"scheduler_{date.today()}.log")

os.makedirs(LOG_DIR, exist_ok=True)

class Logger:
    def __init__(self, filepath):
        self.terminal = sys.stdout
        self.log = open(filepath, "a", buffering=1)
    
    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)
        self.terminal.flush()
        self.log.flush()
    
    def flush(self):
        self.terminal.flush()
        self.log.flush()
    
    def close(self):
        self.log.close()

logger = Logger(LOG_FILE)
sys.stdout = logger

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)

def mark_success():
    with open(LOCK_FILE, "w") as f:
        f.write(f"completed at {datetime.now()}")
    log(f"Lock file created: {LOCK_FILE}")

def already_successful():
    return os.path.exists(LOCK_FILE)

def cleanup_old_locks():
    try:
        for f in os.listdir(SCRIPT_DIR):
            if f.startswith("scheduler_done_") and f.endswith(".lock"):
                filepath = os.path.join(SCRIPT_DIR, f)
                age_days = (datetime.now().timestamp() - os.path.getmtime(filepath)) / 86400
                if age_days > 7:
                    os.remove(filepath)
                    log(f"Removed old lock file: {f}")
    except Exception as e:
        log(f"Error cleaning old locks: {e}")

def get_tickers():
    try:
        tickers = tr.read_scrips_from_sheet()
        if tickers is not None:
            if hasattr(tickers, 'columns') and 'Ticker' in tickers.columns:
                return tickers['Ticker'].dropna().unique().tolist()
            elif isinstance(tickers, list):
                return tickers
    except Exception as e:
        log(f"Error getting tickers from sheet: {e}")
    
    log("Falling back to cache scan for tickers")
    cache_dir = os.path.join(SCRIPT_DIR, "cache")
    if os.path.exists(cache_dir):
        return [f.replace("_1440.csv", "") for f in os.listdir(cache_dir) if f.endswith("_1440.csv")]
    return []

def get_indices():
    try:
        return tr.get_nse_indices()
    except Exception as e:
        log(f"Error getting indices: {e}")
        return []

def send_telegram_message(message):
    try:
        if TELEGRAM_TOKEN == "<your-telegram-bot-token>" or TELEGRAM_CHAT_ID == "<your-chat-id>":
            log("Telegram credentials not configured, skipping notification")
            return
        
        notifier.send_telegram_message(TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, message)
        log(f"Sent Telegram message")
    except Exception as e:
        log(f"Error sending Telegram message: {e}")

def send_signal_report():
    try:
        rec_file = os.path.join(SCRIPT_DIR, "cached_results", "recommendations.csv")
        if not os.path.exists(rec_file):
            log("recommendations.csv not found, skipping signal report")
            return
        
        rec_data = pd.read_csv(rec_file)
        
        strategies_config = [
            ("Fantastic_Indicator", "Fantastic Strategy", ['Ticker', 'Fantastic_Signal', 'Fantastic_Buy_Date']),
            ("HighLow_Strategy", "52W High Low", ['Ticker', 'HighLow_Signal', 'HL_Low_Found_Date']),
            ("Envelope_Strategy", "Envelope Strategy", ['Ticker', 'Envelope_Signal', 'Envelope_Buy_Date']),
            ("Super_Strategy", "Super Strategy", ['Ticker', 'Super_Signal', 'Super_Buy_Date']),
            ("RSI20_Strategy", "RSI20 Strategy", ['Ticker', 'RSI20_Signal', 'RSI20_Buy_Date']),
            ("BB_Strategy", "Bollinger Band", ['Ticker', 'BB_Signal', 'BB_Buy_Date']),
            ("SMA_Strategy", "SMA Strategy", ['Ticker', 'SMA_Signal', 'SMA_Buy_Date']),
            ("Knoxville_Strategy", "Knoxville Strategy", ['Ticker', 'KV_Signal', 'KV_Buy_Date']),
        ]
        
        for strat_name, title, cols in strategies_config:
            if all(col in rec_data.columns for col in cols):
                df = rec_data[cols].dropna(how='all')
                log(f"Sending {title} signals to Telegram")
                notifier.send_telegram_report(TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, title, df, cols)
        
        log("Completed: Signal reports sent to Telegram")
    except Exception as e:
        log(f"Error sending signal report: {e}")
        log(traceback.format_exc())

def main():
    start_time = datetime.now()
    
    log("=" * 80)
    log(f"SCHEDULER STARTED at {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    log("=" * 80)
    
    if already_successful():
        log(f"Scheduler already completed successfully for today. Exiting.")
        return
    
    cleanup_old_locks()
    
    now = datetime.now()
    required_time = now.replace(hour=MARKET_CLOSE_HOUR, minute=MARKET_CLOSE_MINUTE, second=0)
    
    if now < required_time:
        log(f"Too early! Current time: {now.strftime('%H:%M')}, Required: {required_time.strftime('%H:%M')}")
        log("Exiting. Run this script after market close.")
        return
    
    log(f"Time check passed: {now.strftime('%H:%M')} >= {required_time.strftime('%H:%M')}")
    
    stats = {
        'stocks_synced': 0,
        'stocks_failed_sync': 0,
        'indices_synced': 0,
        'indices_failed_sync': 0,
        'strategies_completed': 0,
        'tickers_processed': 0,
        'tickers_failed': 0
    }
    
    try:
        log("\n" + "=" * 80)
        log("STEP 1: Loading tickers and indices")
        log("=" * 80)
        
        tickers = get_tickers()
        indices = get_indices()
        
        log(f"Loaded {len(tickers)} stocks")
        log(f"Loaded {len(indices)} indices")
        
        if not tickers and not indices:
            log("No tickers or indices found! Exiting.")
            return
        
        log("\n" + "=" * 80)
        log("STEP 2: Logging into Angel One")
        log("=" * 80)
        
        try:
            helper_angel.login_historical()
            log("Successfully logged into Angel One Historical API")
        except Exception as e:
            log(f"Failed to login to Angel One: {e}")
            log("Cannot proceed without API access. Exiting.")
            return
        
        log("\n" + "=" * 80)
        log(f"STEP 3: Syncing {len(tickers)} stocks (FULL MODE)")
        log("=" * 80)
        
        try:
            failed_stocks = tr.update_prices_full_mode_cache(tickers)
            stats['stocks_synced'] = len(tickers) - len(failed_stocks)
            stats['stocks_failed_sync'] = len(failed_stocks)
            log(f"Stock sync completed: {stats['stocks_synced']} success, {stats['stocks_failed_sync']} failed")
        except Exception as e:
            log(f"Error syncing stocks: {e}")
            log(traceback.format_exc())
        
        log("\n" + "=" * 80)
        log(f"STEP 4: Syncing {len(indices)} indices")
        log("=" * 80)
        
        failed_indices = []
        for i, idx in enumerate(indices, 1):
            try:
                log(f"[{i}/{len(indices)}] Syncing {idx}...")
                result = tr.sync_stock_data(idx, '1440')
                if result is None or result.empty:
                    failed_indices.append(idx)
                    stats['indices_failed_sync'] += 1
                else:
                    stats['indices_synced'] += 1
            except Exception as e:
                log(f"Error syncing {idx}: {e}")
                failed_indices.append(idx)
                stats['indices_failed_sync'] += 1
        
        log(f"Indices sync completed: {stats['indices_synced']} success, {stats['indices_failed_sync']} failed")
        
        log("\n" + "=" * 80)
        log(f"STEP 5: Running all 8 strategies for {len(tickers)} stocks")
        log("=" * 80)
        
        strategies = [
            ("Fantastic_Indicator", tr.Fantastic_Indicator),
            ("HighLow_Strategy", tr.HighLow_Strategy),
            ("Envelope_Strategy", tr.Envelope_Strategy),
            ("Super_Strategy", tr.Super_Strategy),
            ("RSI20_Strategy", tr.RSI20_Strategy),
            ("BB_Strategy", tr.BB_Strategy),
            ("Knoxville_Strategy", tr.Knoxville_Strategy),
            ("SMA_Strategy", tr.SMA_Strategy),
        ]
        
        for strat_idx, (strat_name, strat_func) in enumerate(strategies, 1):
            log(f"\n[{strat_idx}/8] Running {strat_name}...")
            ticker_success = 0
            ticker_failed = 0
            
            for ticker_idx, ticker in enumerate(tickers, 1):
                try:
                    if ticker_idx % 100 == 0:
                        log(f"  Progress: {ticker_idx}/{len(tickers)} stocks...")
                    
                    strat_func(ticker, verbose=False, force_refresh=False)
                    ticker_success += 1
                except Exception as e:
                    log(f"  Error in {strat_name} for {ticker}: {e}")
                    ticker_failed += 1
            
            stats['strategies_completed'] += 1
            stats['tickers_processed'] += ticker_success
            stats['tickers_failed'] += ticker_failed
            log(f"{strat_name} completed: {ticker_success} success, {ticker_failed} failed")
        
        log("\n" + "=" * 80)
        log("STEP 6: Sending Telegram notifications")
        log("=" * 80)
        
        send_signal_report()
        
        mark_success()
        
        end_time = datetime.now()
        duration = end_time - start_time
        
        summary = f"""Scheduler Completed Successfully

Execution Time: {duration.total_seconds():.1f} seconds

Data Sync:
  Stocks: {stats['stocks_synced']}/{len(tickers)} synced
  Indices: {stats['indices_synced']}/{len(indices)} synced

Strategies:
  {stats['strategies_completed']}/8 strategies completed
  {stats['tickers_processed']} tickers processed

Date: {end_time.strftime('%Y-%m-%d %H:%M:%S')}
"""
        send_telegram_message(summary)
        
        log("\n" + "=" * 80)
        log(f"SCHEDULER COMPLETED SUCCESSFULLY")
        log(f"Total execution time: {duration.total_seconds():.1f} seconds")
        log("=" * 80)
        
    except Exception as e:
        log(f"\nFATAL ERROR in scheduler: {e}")
        log(traceback.format_exc())
        
        error_msg = f"Scheduler Failed\n\nError: {str(e)[:200]}\n\nCheck logs for details."
        send_telegram_message(error_msg)

if __name__ == "__main__":
    try:
        main()
    finally:
        if 'logger' in globals():
            logger.close()
