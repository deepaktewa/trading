import pandas as pd
from trading_recommendations import Fantastic_Indicator

hist_df, status = Fantastic_Indicator("NSE:RAILTEL-EQ", force_refresh=True, verbose=True)
print("Returned status:", status)
print("Latest History:")
if not hist_df.empty:
    print(hist_df.tail(2))
