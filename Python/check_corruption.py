
import os
import pandas as pd

cache_dir = "cache"
files = [f for f in os.listdir(cache_dir) if f.endswith("_1440.csv")]

for f in files:
    path = os.path.join(cache_dir, f)
    try:
        df = pd.read_csv(path)
        # Check for column consistency
        if len(df.columns) != 6:
            print(f"Corrupted (Cols): {f} has {len(df.columns)} columns")
            continue
        
        # Check for mixed types in numeric columns
        for col in ['open', 'high', 'low', 'close', 'volume']:
            if col in df.columns:
                if df[col].dtype == 'object':
                    # Find the first row that is not a number
                    bad_rows = df[pd.to_numeric(df[col], errors='coerce').isna()]
                    if not bad_rows.empty:
                        print(f"Corrupted (Type): {f} in column {col} has values like {bad_rows[col].iloc[0]}")
                        
    except Exception as e:
        print(f"Error reading {f}: {e}")
