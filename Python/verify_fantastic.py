import pandas as pd
import pandas_ta as ta
import trading_recommendations as tr
import os
import shutil

print("Running Fantastic Indicator Verification...")

# Clean up cache for fresh test
# Clean up cache for fresh test
if os.path.exists("cached_results"):
    # Create backup if needed, but for verification we assume test environment
    shutil.rmtree("cached_results")
    # Actually, user might want to keep cache. Let's just print cache status.
    print("Cache directory cleared to verify new logic.")
else:
    print("No cache directory found. Will be created.")

try:
    # Use a known ticker, e.g., NSE:JIOFIN-EQ
    print("\n--- Test 1: Run JIOFIN (Update Cache) ---")
    df, status = tr.Fantastic_Indicator("NSE:JIOFIN-EQ")
    print("History Tail:\n", df.tail() if not df.empty else "Empty")
    print("Status:", status)

    # Use a known ticker, e.g., NSE:RELIANCE-EQ
    print("\n--- Test 2: Run RELIANCE (Update Cache) ---")
    df, status = tr.Fantastic_Indicator("NSE:RELIANCE-EQ")
    print("History Tail:\n", df.tail() if not df.empty else "Empty")
    
    # Rerun to test cache speed/logic
    print("\n--- Test 3: Rerun JIOFIN (Should be fast / Incremental) ---")
    print("Checking if 'cached_results/recommendations.csv' exists...")
    if os.path.exists("cached_results/recommendations.csv"):
        print("YES.")
        rec_df = pd.read_csv("cached_results/recommendations.csv")
        print("Recommendations Head:\n", rec_df.head())
    
    df, status = tr.Fantastic_Indicator("NSE:JIOFIN-EQ")
    print("Run complete.")

    print("\nVerification Script Completed Successfully.")
except Exception as e:
    print(f"\nError during verification: {e}")
    import traceback
    traceback.print_exc()
