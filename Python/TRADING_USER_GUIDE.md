# Trading Dashboard: Simple User Guide & Strategy Logic

This guide explains how to use your Trading Dashboard and the simple "story" behind each of your strategies.

---

## 📅 Your Daily Routine

1.  **Morning/Afternoon (Before 4:00 PM)**:
    -   You can run "Refresh All" to see the latest available data (usually from the previous day's close). 
    -   The system is optimized to be **fast**—it won't re-download data it already has from your current session.

2.  **Evening (After 4:00 PM)**:
    -   Run "Refresh All" once. This calculates the **Final Signal** for the day using the newly closed market prices.
    -   This is the best time to check your "Buy" and "Sell" recommendations for the next trading day.

---

## 🎯 The Three Strategies (Simplified)

### 1. 🚀 Fantastic Strategy ("The Oversold Bounce")
*   **The Idea**: You are looking for a stock that has been "beaten down" too much and is ready for a quick relief rally.
*   **Action**: 
    -   **BUY**: When the stock is far from its yearly peak and is extremely oversold (all indicators are "bottoming out").
    -   **GOAL**: Capture a quick **5% profit** and exit.

### 2. 📉 52 Week High/Low Strategy ("Support & Resistance")
*   **The Idea**: You are buying at the very bottom of a long-term range (18 months) and selling at the very top.
*   **Action**:
    -   **BUY**: When the price is touching its **18-month low**.
    -   **SELL**: When the price reaches its **18-month high**.
*   **Goal**: Long-term gains by buying when everyone else is fearful at the lows.

### 3. 🛡️ Envelope Strategy ("The Rubber Band")
*   **The Idea**: Prices usually act like a rubber band around their "average" price (the 200-day SMA). If they stretch too far, they snap back.
*   **Action**:
    -   **BUY (Low Line)**: When the price stretches **13% below** its average.
    -   **BUY (Mid Line)**: When it touches its average price (200 SMA).
    -   **SELL**: When it stretches **13% above** its average.
*   **Goal**: Profit from the "snap back" to the mean price.

---

## ⚡ Key Features to Remember

### ✅ Hierarchical Refresh (Lightning Fast)
The system uses a three-layer check to ensure maximum speed:
1. **RAM Check**: Instant retrieval if you've already scanned in this session.
2. **File Check**: If you've scanned this stock for *any* strategy today, the system remembers and skips the market download for all other strategies.
3. **API Fetch**: Only downloads from the broker if the stock hasn't been touched at all today.

### 🔄 Force Scan (The Reset)
If you think the data is wrong or you've manually changed something in your files, check the **"Force Scan"** box in the sidebar. This tells the system: *"Forget the cache, re-fetch everything from the market and re-calculate from scratch."*

### 📋 Recommendation Report
The main table shows you the **latest signal** (BUY, SELL, or HOLD) for every stock you track. 
- **Last Processed Date**: The date of the actual stock price (candle) used for the scan.
- **Run Date**: The real-world date and time the system actually performed the scan.
