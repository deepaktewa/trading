import pandas as pd
import os
from oauth2client.service_account import ServiceAccountCredentials
from gspread_pandas import Spread

def compare_sheets():
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    
    if not os.path.exists("gspread2.json"):
        print("Error: gspread2.json not found.")
        return

    creds = ServiceAccountCredentials.from_json_keyfile_name("gspread2.json", scope)
    spread = Spread("TradeLogBook", creds=creds)
    
    print("Reading 'Sheet3.1'...")
    try:
        df_old = spread.sheet_to_df(index=None, sheet="Sheet3.1")
        print(f"Sheet3.1 columns: {df_old.columns.tolist()}")
    except Exception as e:
        print(f"Error reading Sheet3.1: {e}")

    print("\nReading 'Sheet3.1 5Apr'...")
    try:
        df_new = spread.sheet_to_df(index=None, sheet="Sheet3.1 5Apr")
        print(f"Sheet3.1 5Apr columns: {df_new.columns.tolist()}")
        print("\nFirst row of data:")
        print(df_new.iloc[0].to_dict())
    except Exception as e:
        print(f"Error reading Sheet3.1 5Apr: {e}")

if __name__ == "__main__":
    compare_sheets()
