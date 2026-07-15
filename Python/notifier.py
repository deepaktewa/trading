import requests
import pandas as pd
import numpy as np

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
