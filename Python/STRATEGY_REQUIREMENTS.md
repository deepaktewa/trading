# Strategy Requirements & Logic

This document outlines the specific technical requirements and logic for the three trading strategies implemented in the Trading Dashboard.

---

## 1. Fantastic Strategy 🚀
**Objective**: Identify heavily oversold and depressed stocks for a quick mean-reversion target.

### Buy Signal Conditions:
- **Price Relationship**: Current Price < SMA(10) < SMA(20) < SMA(50).
- **Stochastic RSI**: Both %K and %D must be below **20** (Oversold).
- **52-Week High Distance**: Current Price must be at least **27% below** its 52-week high.

### Exit Logic:
- **Target Price**: Standard target is **5.0% gain** from the next available open price after the signal.
- **Entry**: Buy on the next trading day's Open.

---

## 2. 52 Week High Low Strategy (18-Month Mean Reversion) 📉
**Objective**: Long-term strategy identifying stocks near multi-year lows.

### Logic Definitions:
- **Lookback Window**: Uses a rolling **18-month (548-day)** window for all calculations.
- **Min/Max**: Tracks the lowest low and highest high within this period.

### Signals:
- **BUY**: Triggered when the current day's Low is within **5% of the 18-month LOW** (`Low <= 18m_Min * 1.05`).
- **SELL**: Triggered when the current day's High is within **5% of the 18-month HIGH** (`High >= 18m_Max * 0.95`).

---

## 3. Envelope Strategy (200 SMA Mean Reversion) 🛡️
**Objective**: Volatility-band strategy assuming price returns to the long-term moving average.

### Indicators:
- **Mid Line**: 200-day Simple Moving Average (SMA).
- **High Line (Upper Band)**: Mid Line + 13% (`Mid * 1.13`).
- **Low Line (Lower Band)**: Mid Line - 13% (`Mid * 0.87`).

### Signal Thresholds:
- **Buy (Low Line)**: Price is within 5% of the Low Line (`Low <= Low Line * 1.05`).
- **Buy (Mid Line)**: Price touches or drops below the 200 SMA (`Low <= Mid Line`).
- **Sell**: Price is within 3% of the High Line (`High >= High Line * 0.97`).

---

## Data Fetching & Persistent Coordination
- **Hierarchical Caching**: The system uses a **Memory → CSV → API** check sequence to minimize redundant data fetching.
- **Coordination Column**: `Last_Processed_Date` in `recommendations.csv` acts as a shared indicator that the stock's data is fresh for the current day.
- **Strategy Independence**: Each strategy maintains its own dedicated columns (`{Strategy}_Signal`, `{Strategy}_Run_Date`, etc.) to ensure a single scan updates all relevant metrics reliably.
- **Concurrency Safety**: A global `csv_lock` ensures that sequential strategy refreshes do not collide when writing to the master file.
- **Market Cutoff**: Today's candle is only added to the permanent cache **after 16:00 (4:00 PM)** market close.
