import trading_recommendations as tr
import pandas as pd

ticker = "NSE:ITC-EQ"
# Fetch data
df = tr.stockname(ticker, 1440, 2000)
df.columns = [c.lower() for c in df.columns]

# Calc Indicators
df['roll_min_18m'] = df['low'].rolling(window='548D', min_periods=300).min()
df['prev_low_18m'] = df['roll_min_18m'].shift(1)
df['buy_target'] = df['prev_low_18m'] * 1.05

# Last few rows
print(df[['open', 'high', 'low', 'close', 'prev_low_18m', 'buy_target']].tail(5))

last_row = df.iloc[-1]
print(f"\nLast Date: {df.index[-1]}")
print(f"Low: {last_row['low']}")
print(f"Buy Target: {last_row['buy_target']}")
print(f"Condition (Low <= Target): {last_row['low'] <= last_row['buy_target']}")
