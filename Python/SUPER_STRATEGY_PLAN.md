# Super Strategy (20% Rally) — Implementation Plan ✅ CORRECTED

## Confirmed Understanding

---

### Step 1 — Rally Detection

Scan historical daily candles from **01-Jan-2023** forward.

A **valid Rally** is defined as:
- **Candle definition**: Green candle = `close > open` (single candle body is bullish) ✅
- **Rally Start (RS)**: The **LOW price** of the first green candle in the sequence ✅
- **Consecutive**: Every candle in the rally must be green — no gaps, no red candles
- **Minimum move**: `(last_green_HIGH - RS) / RS >= 20%` ✅ uses **high** of last green candle
- **Trend Validation**: The **Rally Start (RS) Price** (Low of the first green candle) must be **below the 200-day DMA** of that same day. ✅
- **Rally End**: The candle just before the first red candle (`close < open`) that breaks the streak
- **Rally High**: `HIGH` of the last green candle in the streak ✅

---

### Step 2 — Buy Trigger

After a rally completes (first red candle observed), watch future candles for price to return to RS:

- **Buy Condition**: Any future candle's `low <= RS` ✅
- **Buy Price**: RS (low of the first green candle)
- **One trade per rally**: Once a buy is triggered for a rally, no second buy on the same rally
- **Trade stacking ALLOWED**: A new buy from a *different* rally CAN open even if a previous rally's trade is still open ✅

---

### Step 3 — Sell Target

- **Target Price**: **HIGH of the last green candle** in the rally (= Rally High) ✅
- **Sell Condition**: `high >= Target_Price` on any future candle
- **Sell Price**: Target_Price (exact)
- If target not hit: Trade stays open (`Sell_Date = NaT`, `Days_Held = -1`)

---

### Step 4 — History Schema

**File**: `cached_results/super_strategy_history.csv`

| Column | Description |
|--------|-------------|
| Ticker | Stock symbol |
| Rally_Start_Date | Date of first green candle |
| Rally_End_Date | Date of last green candle before red |
| Rally_Start_Price | **Low** of first green candle (= RS = Buy Price) |
| Rally_High | **High** of last green candle (= Target Price) |
| Rally_Pct | `(Rally_High - RS) / RS * 100` |
| Buy_Date | Date price returned to RS (low <= RS) |
| Buy_Price | RS |
| Target_Price | Rally_High |
| Sell_Date | Date target hit (NaT if open) |
| Sell_Price | Rally_High (or NaT) |
| Gain_Pct | `(Sell - Buy) / Buy * 100` |
| Days_Held | Calendar days held (-1 if open) |

---

### Step 5 — Resume / Incremental Logic ✅ Corrected

- On each **Refresh**, load existing `super_strategy_history.csv`
- Find `Super_Last_Processed_Date` for this ticker
- **Resume scan from `Last_Processed_Date - 8 days`** (overlap buffer to avoid missing boundary rallies) ✅
- Re-evaluate any open trades (no Sell_Date) against new candle data
- Deduplicate by Rally_Start_Date before saving

---

### Step 6 — Recommendations CSV — Super_Signal Logic

The `Super_Signal` column in `recommendations.csv` reflects the **current state of the latest trade** for each ticker:

| State | Super_Signal |
|-------|--------------|
| Buy triggered (open trade, target not yet hit) | **"BUY"** |
| Target reached (trade closed) | **"SELL"** |
| No active rally/trade | blank / "HOLD" |

---

### Step 7 — History CSV Write Logic ✅ Corrected

The history CSV tracks **BUY entries only** — no separate SELL rows:

| Event | Action |
|-------|--------|
| Buy triggered (low <= RS) | **Append new row** with Buy_Date, Buy_Price, Target_Price; Sell columns left blank |
| Sell triggered (high >= Target) | **Update the same row** — fill in Sell_Date, Sell_Price, Gain_Pct, Days_Held |
| Trade still open | Row stays with blank Sell columns (Days_Held = -1) |

---

### Step 8 — Dashboard Integration

- New column group in main recommendations table — **synced with other strategy views**:

| Column | Description |
|--------|-------------|
| Super_Signal | "BUY" if active open trade exists, else blank |
| Super_RS_Price | Rally Start Price (buy price) |
| Super_Target_Price | Rally High (sell target) |
| Super_Possible_Gain_Pct | `(Target - RS) / RS * 100` — max possible gain |
| Super_Pct_from_52W_High | Current price vs 52-week high (same calc as other views) |
| Super_Last_Processed_Date | Last candle scanned |

---

## ✅ APPROVED — Ready for Implementation

| # | Question | Answer |
|---|----------|--------|
| Q1 | Green candle definition | `close > open` ✅ |
| Q2 | Target price | HIGH of last green candle in the rally ✅ |
| Q3 | Trade stacking | Different rally buys CAN coexist simultaneously ✅ |
| Q4 | Rally Start Price | **LOW** of the first green candle ✅ |
| Q5 | Signal in recommendations | BUY (open) → SELL (target reached) ✅ |
| Q6 | Resume logic | Last_Processed_Date − 8 days ✅ |
| Q7 | 200 DMA Filter | **Prerequisite**: RS Price must be below 200 DMA on RS date ✅ |
