import pandas as pd
from trading_recommendations import stockname

df = stockname("NSE:RAILTEL-EQ", 1440, 200, allow_fetch=False)
if df is not None:
    print(df[df.index >= '2026-04-10'].head(10)[['high', 'close']])
