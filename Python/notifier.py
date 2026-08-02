import requests
import pandas as pd
import numpy as np
import json
import os

SNAPSHOT_FILE = os.path.join("cached_results", "telegram_signal_snapshot.json")


def load_signal_snapshot():
    """Loads the last-sent-signals snapshot, keyed by report_key -> {row_key: {col: val}}."""
    if os.path.exists(SNAPSHOT_FILE):
        try:
            with open(SNAPSHOT_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_signal_snapshot(snapshot):
    """Persists the full snapshot in one write (call once after all reports are built)."""
    os.makedirs(os.path.dirname(SNAPSHOT_FILE), exist_ok=True)
    with open(SNAPSHOT_FILE, "w") as f:
        json.dump(snapshot, f, indent=2, default=str)


def build_signal_records(df, columns, key_col='Ticker', extra_key_col=None):
    """
    Builds {row_key: {col: val}} from df for diffing/snapshotting.
    extra_key_col lets strategies where one ticker can carry multiple
    simultaneous signals (e.g. SnR channels) key on Ticker+that column too.
    """
    records = {}
    for _, row in df.iterrows():
        key = str(row.get(key_col, ''))
        if extra_key_col and extra_key_col in df.columns:
            try:
                key = f"{key}_{float(row[extra_key_col]):.2f}"
            except Exception:
                pass
        records[key] = {c: row.get(c) for c in columns}
    return records


def diff_signal_records(current_records, previous_records):
    """Splits current vs previous {row_key: {col: val}} dicts into new/existing/deleted row-dict lists."""
    current_keys = set(current_records)
    previous_keys = set(previous_records)
    new_rows = [current_records[k] for k in current_keys - previous_keys]
    existing_rows = [current_records[k] for k in current_keys & previous_keys]
    deleted_rows = [previous_records[k] for k in previous_keys - current_keys]
    return new_rows, existing_rows, deleted_rows

def clean_for_filt(x):
    try: 
        if pd.isna(x): return 0.0
        return float(str(x).replace("%", "").replace(",", "").replace("₹", "").strip())
    except: 
        return 0.0

def generate_markdown_table(df, columns):
    """
    Generates a compact Markdown table for Telegram.
    """
    if df.empty:
        return "No data found matching criteria."
    
    # Abbreviation mapping for headers to save space
    header_map = {
        'Ticker': 'Stk',
        'CS': 'CS',
        'Pct_From_52W_High': '52WH%',
        'Pct_From_2Y_High': '2YH%',
        'Super_Pct_from_52W_High': '52WH%',
        'BB_Pct_from_52W_High': '52WH%',
        'SMA_Pct_from_52W_High': '52WH%',
        'Pct_Buy_From_CMP': 'CMP%',
        'pct_buy_from_CMP': 'CMP%',
        'BB_Pct_Buy_From_CMP': 'CMP%',
        'SMA_Pct_Buy_From_CMP': 'CMP%',
        'Pct_low_From_CMP': 'Low%',
        'Fantastic_Signal': 'Sig',
        'HighLow_Signal': 'Sig',
        'Envelope_Signal': 'Sig',
        'Super_Signal': 'Sig',
        'BB_Signal': 'Sig',
        'SMA_Signal': 'Sig',
        'Signal Type': 'Sig',
        'Fantastic_Buy_Price': 'Prc',
        'Envelope_Buy_Price': 'Prc',
        'Super_Target_Price': 'Tgt',
        'Fantastic_Buy_Date': 'Date',
        'Envelope_Buy_Date': 'Date',
        'Super_Buy_Date': 'Date',
        'BB_Buy_Date': 'Date',
        'SMA_Buy_Date': 'Date',
        'HL_Low_Found_Date': 'Date',
        'Buy Date': 'Date',
        # SnR Major
        'SnR_Maj_Signal': 'Sig',
        'SnR_Maj_Support': 'Sup',
        'SnR_Maj_Resistance': 'Res',
        'SnR_Maj_Pct_From_Support': 'Sup%',
        'SnR_Maj_Pct_From_Resistance': 'Res%',
        'SnR_Maj_Channel_Gain_Pct': 'Ch%',
        'SnR_Maj_Score': 'Score',
        'SnR_Maj_CMP': 'CMP',
        'SnR_Maj_Run_Date': 'Date',
        # SnR Swing
        'SnR_Swg_Signal': 'Sig',
        'SnR_Swg_Support': 'Sup',
        'SnR_Swg_Resistance': 'Res',
        'SnR_Swg_Pct_From_Support': 'Sup%',
        'SnR_Swg_Pct_From_Resistance': 'Res%',
        'SnR_Swg_Channel_Gain_Pct': 'Ch%',
        'SnR_Swg_Score': 'Score',
        'SnR_Swg_CMP': 'CMP',
        'SnR_Swg_Run_Date': 'Date',
        # SnR Short
        'SnR_Sht_Signal': 'Sig',
        'SnR_Sht_Support': 'Sup',
        'SnR_Sht_Resistance': 'Res',
        'SnR_Sht_Pct_From_Support': 'Sup%',
        'SnR_Sht_Pct_From_Resistance': 'Res%',
        'SnR_Sht_Channel_Gain_Pct': 'Ch%',
        'SnR_Sht_Score': 'Score',
        'SnR_Sht_CMP': 'CMP',
        'SnR_Sht_Run_Date': 'Date',
        # 67 Ka Funda
        'S67_Signal': 'Sig',
        'S67_Entry_Price': 'Entry',
        'S67_Target_Price': 'Tgt',
        'S67_Pct_Down_At_Entry': 'Dn%',
        'S67_Pct_From_Entry_CMP': 'CMP%',
        'S67_Entry_Date': 'Date',
        'S67_Curr_Pct_From_3Yr_High': '3YH%',
    }

    display_df = df[columns].copy()
    
    # Shorten Tickers
    if 'Ticker' in display_df.columns:
        display_df['Ticker'] = display_df['Ticker'].astype(str).str.replace("NSE:", "", regex=False).str.replace("-EQ", "", regex=False)

    # Format numeric columns
    for col in display_df.columns:
        if any(ext in col.lower() for ext in ['pct', '%', 'gain', 'price', 'target', 'rs_price']):
            display_df[col] = display_df[col].apply(lambda x: f"{clean_for_filt(x):.1f}" if pd.notna(x) else "NA")
        elif 'date' in col.lower():
            # Shorten dates to MM-DD
            def short_date(x):
                try: 
                    d = pd.to_datetime(x)
                    return d.strftime('%m-%d')
                except: return str(x)
            display_df[col] = display_df[col].apply(short_date)

    # Use abbreviated headers
    new_headers = [header_map.get(c, c[:5]) for c in columns]
    
    # --- Alignment Logic ---
    # 1. Convert all values to strings for length calculation
    str_data = display_df.astype(str).values.tolist()
    
    # 2. Find max width for each column (including headers)
    col_widths = []
    for i, head in enumerate(new_headers):
        max_w = len(head)
        for row in str_data:
            max_w = max(max_w, len(row[i]))
        col_widths.append(max_w)

    # 3. Format header and separator
    header_line = " | ".join([new_headers[i].ljust(col_widths[i]) for i in range(len(new_headers))])
    sep_line = "-|-".join(["-" * col_widths[i] for i in range(len(new_headers))])
    
    # 4. Format rows
    formatted_rows = []
    for row in str_data:
        formatted_rows.append(" | ".join([row[i].ljust(col_widths[i]) for i in range(len(row))]))
    
    return f"{header_line}\n{sep_line}\n" + "\n".join(formatted_rows)

def send_telegram_report(token, chat_id, title, df, columns):
    """
    Sends a formatted report to Telegram.
    """
    if df.empty:
        return False
        
    table_md = generate_markdown_table(df, columns)
    
    # Telegram character limit is 4096. 
    # Tables are best viewed in fixed-width font.
    full_message = f"📊 *{title}*\n\n```\n{table_md}\n```"
    
    # Truncate if too long (simple approach)
    if len(full_message) > 4000:
        full_message = full_message[:3990] + "\n(Truncated...)\n```"

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": full_message,
        "parse_mode": "Markdown"
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending Telegram report: {e}")
        return False


def generate_diff_report_text(title, new_df, existing_df, deleted_df, columns):
    """Builds a 3-section (New/Existing/Removed) message body for a signal diff report."""
    parts = [f"📊 *{title}*"]

    parts.append(f"\n🆕 *New Signals* ({len(new_df)})")
    parts.append(f"```\n{generate_markdown_table(new_df, columns)}\n```" if not new_df.empty else "_None_")

    parts.append(f"\n📌 *Existing Signals* ({len(existing_df)})")
    parts.append(f"```\n{generate_markdown_table(existing_df, columns)}\n```" if not existing_df.empty else "_None_")

    parts.append(f"\n❌ *Removed Signals* ({len(deleted_df)})")
    parts.append(f"```\n{generate_markdown_table(deleted_df, columns)}\n```" if not deleted_df.empty else "_None_")

    return "\n".join(parts)


def send_telegram_diff_report(token, chat_id, title, new_df, existing_df, deleted_df, columns):
    """
    Sends a New/Existing/Removed signal-diff report to Telegram.
    Returns False (without sending) only if all three sections are empty.
    """
    if new_df.empty and existing_df.empty and deleted_df.empty:
        return False

    full_message = generate_diff_report_text(title, new_df, existing_df, deleted_df, columns)

    # Telegram character limit is 4096. Truncate if too long (simple approach,
    # same as send_telegram_report — may cut a fenced code block mid-table).
    if len(full_message) > 4000:
        full_message = full_message[:3990] + "\n(Truncated...)\n```"

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": full_message,
        "parse_mode": "Markdown"
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending Telegram diff report: {e}")
        return False
