
import pandas as pd
import os

REC_FILE = "cached_results/recommendations.csv"
if os.path.exists(REC_FILE):
    try:
        df = pd.read_csv(REC_FILE)
        print("Successfully read REC_FILE without dtype=str")
    except Exception as e:
        print(f"Failed to read REC_FILE: {e}")
