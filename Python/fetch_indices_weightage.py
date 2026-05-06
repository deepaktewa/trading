import requests
import pandas as pd
import json
import os
import argparse
from datetime import datetime

# Popular Indices
POPULAR_INDICES = [
    "NIFTY 50",
    "NIFTY NEXT 50",
    "NIFTY BANK",
    "NIFTY IT",
    "NIFTY MIDCAP 100",
    "NIFTY SMALLCAP 100",
    "NIFTY FMCG",
    "NIFTY PHARMA",
    "NIFTY METAL",
    "NIFTY AUTO"
]

CSV_FILE = "index_weightages.csv"

def get_session():
    """Initializes a requests session with necessary headers."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "en-US,en;q=0.9",
        "Content-Type": "application/json; charset=UTF-8",
        "Referer": "https://www.niftyindices.com/",
        "X-Requested-With": "XMLHttpRequest"
    }
    session = requests.Session()
    # Visit main page to establish session/cookies
    try:
        session.get("https://www.niftyindices.com/", headers=headers, timeout=10)
    except Exception as e:
        print(f"Warning: Failed to establish session with main page: {e}")
    return session, headers

def fetch_index_weightage_from_api(session, headers, index_name):
    """Fetches index weightage data from niftyindices.com blob store."""
    # Encode index name for URL
    encoded_index = index_name.replace(" ", "%20")
    url = f"https://iislliveblob.niftyindices.com/jsonfiles/Sector/SectorialIndexData{encoded_index}_Sector.js"
    
    try:
        response = session.get(url, headers=headers, timeout=20)
        if response.status_code == 200:
            text = response.text
            # The data is wrapped in modelDataAvailable(...)
            if "modelDataAvailable(" in text:
                try:
                    start_idx = text.find("modelDataAvailable(") + len("modelDataAvailable(")
                    end_idx = text.rfind(")")
                    json_str = text[start_idx:end_idx].strip()
                    
                    # Remove trailing commas that are common in these JS files
                    import re
                    json_str = re.sub(r',\s*([\]}])', r'\1', json_str)
                    
                    decoder = json.JSONDecoder()
                    data, _ = decoder.raw_decode(json_str)
                except Exception as je:
                    print(f"JSON parsing error for {index_name}: {je}")
                    with open("/tmp/raw_response.txt", "w") as f:
                        f.write(text)
                    print(f"Raw response saved to /tmp/raw_response.txt. Checked first 200 chars: {json_str[:200]}...")
                    return None
                
                stocks = []
                if 'groups' in data:
                    for sector_group in data['groups']:
                        sector_name = sector_group.get('label', 'Unknown')
                        if 'groups' in sector_group:
                            for stock_group in sector_group['groups']:
                                label = stock_group.get('label', '')
                                # label is usually "SYMBOL WEIGHT%" e.g. "HDFCBANK 10.94%"
                                parts = label.rsplit(' ', 1)
                                symbol = parts[0]
                                weight = stock_group.get('weight', 0)
                                stocks.append({
                                    'Symbol': symbol,
                                    'Weightage': weight,
                                    'Sector': sector_name,
                                    'Date': stock_group.get('date', '')
                                })
                
                if stocks:
                    df = pd.DataFrame(stocks)
                    df['Index'] = index_name
                    df['Last_Updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    return df
            else:
                print(f"Unexpected response format for {index_name}: {text[:100]}...")
        else:
            print(f"Failed to fetch {index_name} from API: HTTP {response.status_code}")
    except Exception as e:
        print(f"Error fetching {index_name} from API: {e}")
    return None

def load_from_cache(index_name):
    """Loads weightage data from CSV cache if available."""
    if os.path.exists(CSV_FILE):
        try:
            df = pd.read_csv(CSV_FILE)
            if 'Index' in df.columns:
                index_data = df[df['Index'] == index_name]
                if not index_data.empty:
                    return index_data
        except Exception as e:
            print(f"Error reading cache file: {e}")
    return None

def save_to_cache(df, index_name):
    """Saves or updates index data in the CSV cache."""
    if os.path.exists(CSV_FILE):
        try:
            master_df = pd.read_csv(CSV_FILE)
            # Remove old data for this index
            master_df = master_df[master_df['Index'] != index_name]
            # Append new data
            master_df = pd.concat([master_df, df], ignore_index=True)
            master_df.to_csv(CSV_FILE, index=False)
        except Exception as e:
            print(f"Error updating cache file: {e}")
            df.to_csv(CSV_FILE, index=False)
    else:
        df.to_csv(CSV_FILE, index=False)

def main():
    parser = argparse.ArgumentParser(description="Fetch NSE Index Stocks and Weightages")
    parser.add_argument("--force", action="store_true", help="Force fetch from API even if cache exists")
    parser.add_argument("--index", type=str, help="Specific index to fetch (default: all popular indices)")
    args = parser.parse_args()

    indices_to_fetch = [args.index] if args.index else POPULAR_INDICES
    
    session, headers = get_session()
    
    for idx in indices_to_fetch:
        print(f"\n{'='*20} {idx} {'='*20}")
        
        cached_df = load_from_cache(idx)
        
        if cached_df is not None and not args.force:
            print(f"Loaded {idx} from cache.")
            df = cached_df
        else:
            print(f"Fetching {idx} from API...")
            df = fetch_index_weightage_from_api(session, headers, idx)
            if df is not None:
                save_to_cache(df, idx)
                print(f"Successfully fetched and cached {idx}.")
            else:
                print(f"Could not fetch {idx} from API.")
                continue
        
        # Display the data
        if df is not None and not df.empty:
            # Typical columns in weightage API: 'CompanyName', 'Weightage', 'Symbol' etc.
            # Names might vary, let's print columns to be sure or handle dynamically
            cols = df.columns.tolist()
            print(f"Columns: {cols}")
            
            # Print top 10 constituents
            # Weightage column name is usually 'Weightage' or 'WeightagePerc'
            weight_col = next((c for c in cols if 'weight' in c.lower()), None)
            name_col = next((c for c in cols if 'company' in c.lower() or 'name' in c.lower() or 'symbol' in c.lower()), None)
            
            if weight_col and name_col:
                # Ensure weightage is numeric for sorting
                df[weight_col] = pd.to_numeric(df[weight_col], errors='coerce')
                sorted_df = df.sort_values(by=weight_col, ascending=False)
                print(sorted_df[[name_col, weight_col]].head(15))
            else:
                print(df.head(15))
        else:
            print(f"No data available for {idx}.")

if __name__ == "__main__":
    main()
