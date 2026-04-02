# DISCLAIMER:
# 1) This sample code is for learning purposes only.
# 2) Always be very careful when dealing with codes in which you can place orders in your account.
# 3) The actual results may or may not be similar to backtested results. The historical results do not guarantee any profits or losses in the future.
# 4) You are responsible for any losses/profits that occur in your account in case you plan to take trades in your account.
# 5) TFU and Aseem Singhal do not take any responsibility of you running these codes on your account and the corresponding profits and losses that might occur.
# 6) The running of the code properly is dependent on a lot of factors such as internet, broker, what changes you have made, etc. So it is always better to keep checking the trades as technology error can come anytime.
# 7) This is NOT a tip providing service/code.
# 8) This is NOT a software. Its a tool that works as per the inputs given by you.
# 9) Slippage is dependent on market conditions.
# 10) Option trading and automatic API trading are subject to market risks

# https://buildmedia.readthedocs.org/media/pdf/technical-analysis-library-in-python/latest/technical-analysis-library-in-python.pdf


import time
import math
from datetime import datetime, timedelta
from pytz import timezone
import ta  # Python TA Lib
import pandas as pd
import pandas_ta as pta  # Pandas TA Libv
import requests
import os
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def importLibrary():
    global shoonya_broker
    global nuvama_broker
    global icici_broker
    global angel_broker
    global alice_broker
    global fyers_broker
    global zerodha_broker
    global upstox_broker
    global helper
    global api_connect
    global breeze
    global alice
    global fyers
    global kc
    global api
    global xt
    global xt1

    if nuvama_broker == 1:
        import nuvama_login
        import helper_nuvama as helper
        api_connect = nuvama_login.api_connect

    if icici_broker == 1:
        import icici_login
        import helper_icici as helper
        breeze = icici_login.breeze

    if angel_broker == 1:
        import helper_angel as helper
        helper.login_trading()
        time.sleep(15)
        helper.login_historical()

    if alice_broker == 1:
        import alice_login
        import helper_alice as helper
        alice = alice_login.alice

    if fyers_broker == 1:
        from fyers_apiv3 import fyersModel
        import helper_fyers as helper
        app_id = open("fyers_client_id.txt", 'r').read()
        access_token = open("fyers_access_token.txt", 'r').read()
        fyers = fyersModel.FyersModel(token=access_token, is_async=False, client_id=app_id)

    if shoonya_broker == 1:
        from NorenApi import NorenApi
        import helper_shoonya as helper
        api = NorenApi()
        api.token_setter()

    if zerodha_broker == 1:
        from kiteconnect import KiteTicker
        from kiteconnect import KiteConnect
        import helper_zerodha as helper
        apiKey = open("zerodha_api_key.txt", 'r').read()
        accessToken = open("zerodha_access_token.txt", 'r').read()
        kc = KiteConnect(api_key=apiKey)
        kc.set_access_token(accessToken)

    if upstox_broker == 1:
        import helper_upstox as helper

    if iifl_broker == 1:
        from Connect import XTSConnect
        import helper_iifl as helper
        """Dealer credentials"""
        with open('iifl_api_key.txt', 'r') as f:
            API_KEY = f.read()
        with open('iifl_secret_key.txt', 'r') as f:
            API_SECRET = f.read()
        with open('user_id.txt', 'r') as f:
            userID = f.read()
        XTS_API_BASE_URL = "https://developers.symphonyfintech.in"
        source = "WEBAPI"

        """Make XTSConnect object by passing your interactive API appKey, secretKey and source"""
        xt = XTSConnect(API_KEY, API_SECRET, source)

        """Using the xt object we created call the interactive login Request"""
        response = xt.interactive_login()
        print("Login: ", response)

        with open('iifl_market_api_key.txt', 'r') as f:
            API_KEY_M = f.read()
        with open('iifl_market_secret_key.txt', 'r') as f:
            API_SECRET_M = f.read()
        # Initialise
        xt1 = XTSConnect(API_KEY_M, API_SECRET_M, source)
        # Login for authorization token
        response = xt1.marketdata_login()
        print("Market Data: ", response)


# If you have any below brokers, then make it 1
shoonya_broker = 0
nuvama_broker = 0
icici_broker = 0
angel_broker = 1
alice_broker = 0
fyers_broker = 0
zerodha_broker = 0
upstox_broker = 0
iifl_broker = 0

importLibrary()

# if you dont want to trade option, make below as 0
tradeOption = 0
stock = "NSE:BALRAMCHIN-EQ"

if tradeOption == 1:
    checkInstrument = helper.getIndexSpot(stock)
else:
    checkInstrument = stock
timeFrame = 5
qty = 50
tradeCEoption = ""
tradePEoption = ""
papertrading = 0  # If paper trading is 0, then paper trading will be done. If paper trading is 1, then live trade
otm = 0
sl_point = 10
target_point = 10
originalEntryPrice = 0
for_every_x_point = 1
trail_by_y_point = 1

# order's details dataframe
tradesDF = pd.DataFrame(columns=["Date", "Symbol", "Direction", "Price", "Qty", "PaperTrading"])

x = 1
close = []
opens = []
high = []
low = []
volume = []

st = 0
# 0 means no trde, but want to enter.
# 1 means buy trade.
# 2 means sell trade.
# -1 no trade and dont want to enter.
candle_formed = 0


def findStrikePriceATM(stock, cepe):
    global tradeCEoption
    global tradePEoption
    name = helper.getIndexSpot(stock)

    strikeList = []
    prev_diff = 10000
    closest_Strike = 10000

    if stock == "BANKNIFTY":
        intExpiry = helper.getBankNiftyExpiryDate()
    elif stock == "NIFTY":
        intExpiry = helper.getNiftyExpiryDate()
    elif stock == "FINNIFTY":
        intExpiry = helper.getFinNiftyExpiryDate()
    ######################################################
    # FINDING ATM
    ltp = helper.getLTP(name)

    if stock == "BANKNIFTY":
        closest_Strike = int(round((ltp / 100), 0) * 100)
        print(closest_Strike)

    elif stock == "NIFTY" or stock == "FINNIFTY":
        closest_Strike = int(round((ltp / 50), 0) * 50)
        print(closest_Strike)

    print("closest", closest_Strike)
    closest_Strike_CE = closest_Strike + otm
    closest_Strike_PE = closest_Strike - otm

    atmCE = helper.getOptionFormat(stock, intExpiry, closest_Strike_CE, "CE")
    atmPE = helper.getOptionFormat(stock, intExpiry, closest_Strike_PE, "PE")

    print(atmCE)
    print(atmPE)

    if (cepe == "CE"):
        # BUY AT MARKET PRICE
        print("In CE placeorder")
        oidentry = placeOrder1(atmCE, "BUY", qty, "MARKET", 0, "regular", papertrading)
        tradeCEoption = atmCE
        print("CE Entry OID: ", oidentry)
    else:
        # BUY AT MARKET PRICE
        print("In PE placeorder")
        oidentry = placeOrder1(atmPE, "BUY", qty, "MARKET", 0, "regular", papertrading)
        tradePEoption = atmPE
        print("PE Entry OID: ", oidentry)

    return oidentry


def exitPosition(tradeOption):
    # Sell existing option
    oidentry = placeOrder1(tradeOption, "SELL", qty, "MARKET", 0, "regular", papertrading)
    print("Exit OID: ", oidentry)
    return oidentry


def placeOrder1(inst, t_type, qty, order_type, price, variety, papertrading=0):
    global api_connect
    global breeze
    global fyers
    global api
    global kc
    global alice
    global xt
    global tradesDF
    global originalEntryPrice
    print("Trade taken. Symbol: ", inst, " Direction: ", t_type, " Quantity: ", qty)

    dt1 = datetime.now()
    tempLtp = helper.getLTP(inst)
    tradesDF.loc[len(tradesDF.index)] = [dt1, inst, t_type, tempLtp, qty, papertrading]
    originalEntryPrice = tempLtp

    if papertrading == 0:
        return 0
    elif (nuvama_broker == 1):
        return helper.placeOrder(inst, t_type, qty, order_type, price, variety, api_connect, papertrading)
    elif (icici_broker == 1):
        return helper.placeOrder(inst, t_type, qty, order_type, price, variety, breeze, papertrading)
    elif (alice_broker == 1):
        return helper.placeOrder(inst, t_type, qty, order_type, price, variety, alice, papertrading)
    elif (fyers_broker == 1):
        return helper.placeOrder(inst, t_type, qty, order_type, price, variety, fyers, papertrading)
    elif (shoonya_broker == 1):
        return helper.placeOrder(inst, t_type, qty, order_type, price, variety, api, papertrading)
    elif (zerodha_broker == 1):
        return helper.placeOrder(inst, t_type, qty, order_type, price, variety, kc, papertrading)
    elif (iifl_broker == 1):
        return helper.placeOrder(inst, t_type, qty, order_type, price, variety, xt, papertrading)
    else:
        return helper.placeOrder(inst, t_type, qty, order_type, price, variety, papertrading)


def getHistorical1(ticker, interval, duration):
    global api_connect
    global breeze
    global fyers
    global kc
    global alice
    global api
    global xt
    global xt1

    if (nuvama_broker == 1):
        # THIS NEEDS TO BE UPDATED FOR STOCK/ETC
        # For index == INDEX, stock == EQUITY, future == FUTUREINDEX, option == OPTIONINDEX
        # optional_param1 = "INDEX", optional_param2 = api_connect
        if ticker[-2:] == "CE" or ticker[-2:] == "PE":
            optional_param1 = "OPTIONINDEX"
        else:
            optional_param1 = "INDEX"
        return helper.getHistorical(ticker, interval, duration, optional_param1, api_connect)
    elif (icici_broker == 1):
        # optional_param1 = breeze
        return helper.getHistorical(ticker, interval, duration, breeze)
    elif (alice_broker == 1):
        # For index == INDEX, otherise == "NO"
        # optional_param1 = alice, optional_param2 = "INDEX"
        return helper.getHistorical(ticker, interval, duration, alice, "INDEX")
    elif (fyers_broker == 1):
        return helper.getHistorical(ticker, interval, duration, fyers)
    elif (shoonya_broker == 1):
        return helper.getHistorical(ticker, interval, duration, api)
    elif (zerodha_broker == 1):
        return helper.getHistorical(ticker, interval, duration, kc)
    elif (iifl_broker == 1):
        return helper.getHistorical(ticker, interval, duration, xt1)
    else:
        return helper.getHistorical(ticker, interval, duration)


####################__INPUT__#####################

def calculate_heiken_ashi(open_prices, high_prices, low_prices, close_prices):
    ha_open = []
    ha_high = []
    ha_low = []
    ha_close = []

    for i in range(len(close_prices)):
        if i == 0:
            ha_open.append(open_prices[0])
            ha_close.append(close_prices[0])
            ha_high.append(high_prices[0])
            ha_low.append(low_prices[0])
        else:
            ha_open.append((ha_open[i - 1] + ha_close[i - 1]) / 2)
            ha_close.append((open_prices[i] + high_prices[i] + low_prices[i] + close_prices[i]) / 4)
            ha_high.append(max(high_prices[i], ha_open[i], ha_close[i]))
            ha_low.append(min(low_prices[i], ha_open[i], ha_close[i]))

    return ha_open, ha_high, ha_low, ha_close


data = getHistorical1(checkInstrument, timeFrame, 1)

stocks = ['NSE:AARTIIND-EQ','NSE:BIOCON-EQ','NSE:TATACHEM-EQ','NSE:INDUSTOWER-EQ','NSE:ADANIENT-EQ','NSE:MOTHERSON-EQ','NSE:UPL-EQ','NSE:ASTRAL-EQ','NSE:HAL-EQ','NSE:JKCEMENT-EQ','NSE:BEL-EQ','NSE:CHAMBLFERT-EQ','NSE:ABBOTINDIA-EQ','NSE:DIVISLAB-EQ','NSE:HINDALCO-EQ','NSE:GMRINFRA-EQ','NSE:IGL-EQ','NSE:ULTRACEMCO-EQ','NSE:ACC-EQ','NSE:HAVELLS-EQ','NSE:ZEEL-EQ','NSE:WIPRO-EQ','NSE:ABFRL-EQ','NSE:ABCAPITAL-EQ','NSE:BSOFT-EQ','NSE:TATASTEEL-EQ','NSE:GNFC-EQ','NSE:MCX-EQ','NSE:SAIL-EQ','NSE:RAMCOCEM-EQ','NSE:HDFCBANK-EQ','NSE:DEEPAKNTR-EQ','NSE:SBIN-EQ','NSE:BANKBARODA-EQ']
historicalDataDict = {}
orbDetailsTempDict = {}
orbDetailsTempDefinition = ["greenHigh", "greenLow", "redHigh", "redLow", "greenFound", "redFound", "SL_1", "SL_2", "ExpProfit_1", "ExpRisk_1", "ExpProfit_2", "ExpRisk_2", "RRR_1", "RRR_2", "Y_High", "Y_Low"]
orbDetailsDict = {}
breakOutDict = {}

dt1 = datetime.now()
z = 1
done = []
# get historical data of all stocks
# todo : add logic for Live data as well
for scrip in stocks:
    historicalDataDict[scrip] = getHistorical1(scrip, timeFrame, 1)
    time.sleep(2)


def getOpeningRangeBreakout():
    for scrip in historicalDataDict:
        scripData = historicalDataDict[scrip]

        if scrip not in orbDetailsTempDict:
            orbDetailsTempDict[scrip] = [0, 0, 0, 0, 0, 0]

        if scrip not in orbDetailsDict:
            scriptDetail = orbDetailsTempDict[scrip]
            for candle in pd.DataFrame(scripData).iterrows():
                candle = candle[1]
                candleOpenPrice = candle['open']
                candleClosePrice = candle['close']
                candleHighPrice = candle['high']
                candleLowPrice = candle['low']
                if candleClosePrice < candleOpenPrice:
                    scriptDetail[orbDetailsTempDefinition.index("redFound")] = 1
                    if scriptDetail[orbDetailsTempDefinition.index("redHigh")] == 0 and scriptDetail[
                        orbDetailsTempDefinition.index("redLow")] == 0:
                        scriptDetail[orbDetailsTempDefinition.index("redLow")] = candleLowPrice
                        scriptDetail[orbDetailsTempDefinition.index("redHigh")] = candleHighPrice
                    else:
                        if scriptDetail[orbDetailsTempDefinition.index("redLow")] > candleLowPrice:
                            scriptDetail[orbDetailsTempDefinition.index("redLow")] = candleLowPrice
                        if scriptDetail[orbDetailsTempDefinition.index("redHigh")] < candleHighPrice:
                            scriptDetail[orbDetailsTempDefinition.index("redHigh")] = candleHighPrice
                else:
                    scriptDetail[orbDetailsTempDefinition.index("greenFound")] = 1
                    if scriptDetail[orbDetailsTempDefinition.index("greenHigh")] == 0 and scriptDetail[
                        orbDetailsTempDefinition.index("greenLow")] == 0:
                        scriptDetail[orbDetailsTempDefinition.index("greenLow")] = candleLowPrice
                        scriptDetail[orbDetailsTempDefinition.index("greenHigh")] = candleHighPrice
                    else:
                        if scriptDetail[orbDetailsTempDefinition.index("greenLow")] > candleLowPrice:
                            scriptDetail[orbDetailsTempDefinition.index("greenLow")] = candleLowPrice
                        if scriptDetail[orbDetailsTempDefinition.index("greenHigh")] < candleHighPrice:
                            scriptDetail[orbDetailsTempDefinition.index("greenHigh")] = candleHighPrice

                if scriptDetail[orbDetailsTempDefinition.index("redFound")] == 1 and scriptDetail[
                    orbDetailsTempDefinition.index("greenFound")] == 1:
                    orbDetailsDict[scrip] = scriptDetail
                    break


def getLiveCandle(tick):
    scripHistoricalData = getHistorical1(tick, timeFrame, 1)
    time.sleep(1)

    return pd.DataFrame(scripHistoricalData).iloc[-1]


def getPreviousCandle(tick):
    scripHistoricalData = getHistorical1(tick, timeFrame, 1)
    time.sleep(1)
    return pd.DataFrame(scripHistoricalData).iloc[-2]

# 0 -> datetime
# 1 -> Open
# 2 -> High
# 3 -> Low
# 4 -> Close
# 5 -> Volume
def coreLogic():
    getOpeningRangeBreakout()
    previousCandle = []

    for scrip in historicalDataDict:
        print("Checking .................",scrip)
        scripData = historicalDataDict[scrip]
        value = orbDetailsDict[scrip]
        for candle in pd.DataFrame(scripData).iterrows():
            checkEntry(candle[1], previousCandle, value, scrip, done)
            previousCandle = candle[1]

    while True:
        if len(orbDetailsDict.keys()) != len(stocks):
            getOpeningRangeBreakout()
            time.sleep(60)
        dt1 = datetime.now()
        if dt1.hour > 15 and dt1.minute > 15:
            break
        if dt1.second <= 1 and dt1.minute % timeFrame == 0:
            for key in orbDetailsDict:
                print("Checking .................->", key)
                value = orbDetailsDict[key]
                checkEntry(getLiveCandle(key), getPreviousCandle(key), value, key, done)


def getOrbHigh(orbDetailOfStock):
    return max(orbDetailOfStock[orbDetailsTempDefinition.index("greenHigh")] , orbDetailOfStock[orbDetailsTempDefinition.index("redHigh")])

def getOrbLow(orbDetailOfStock):
    return max(orbDetailOfStock[orbDetailsTempDefinition.index("greenLow")] , orbDetailOfStock[orbDetailsTempDefinition.index("redLow")])


def checkEntry(currentCandle, previousCandle, orbDetailOfStock, stockName, processedList):
    if orbDetailOfStock[orbDetailsTempDefinition.index("greenFound")] == 1 and orbDetailOfStock[orbDetailsTempDefinition.index("redFound")] == 1:
        if currentCandle['close'] > currentCandle['open'] and currentCandle['high'] > getOrbHigh(orbDetailOfStock):
            if previousCandle.__len__() != 0 and previousCandle['close'] > previousCandle['open'] and previousCandle['high'] > getOrbHigh(orbDetailOfStock) and previousCandle['high'] <= currentCandle['high'] and previousCandle['close'] < getOrbHigh(orbDetailOfStock):
                # orbDetailOfStock[orbDetailsTempDefinition.index("SL_2")]
                print("Found an Entry in : ", stockName, orbDetailOfStock, currentCandle)
                if stockName not in processedList:
                    processedList.append(stockName)



def processStopLoss(currentCandle, orbDetailOfStock):
    if currentCandle['close'] < currentCandle['open']:
        orbDetailOfStock[orbDetailsTempDefinition.index("SL_2")] = orbDetailOfStock[orbDetailsTempDefinition.index("SL_1")]
        orbDetailOfStock[orbDetailsTempDefinition.index("SL_1")] = currentCandle[3]





coreLogic()
# getOpeningRangeBreakout()

print(orbDetailsDict)

quit()

while x == 1:
    # dt1 = datetime.now()
    # entryHour = 9
    # entryMinute = 14
    # entrySecond = 30

    # Find OHLC at the end of the timeframe
    if dt1.second <= 1 and dt1.minute % timeFrame == 0:
        candle_formed = 1
        data = getHistorical1(checkInstrument, timeFrame, 1)

        print(dt1)
        print(data)

        opens = data['open'].to_numpy()
        high = data['high'].to_numpy()
        low = data['low'].to_numpy()
        close = data['close'].to_numpy()
        volume = data['volume'].to_numpy()
        # ttime = data['date']

        if shoonya_broker == 1 or icici_broker == 1:
            opens = [float(x) for x in opens]
            high = [float(x) for x in high]
            low = [float(x) for x in low]
            close = [float(x) for x in close]
            if (volume[-1] != ''):
                volume = [float(x) for x in volume]

        # how to use heiken ashi
        ha_open, ha_high, ha_low, ha_close = calculate_heiken_ashi(opens, high, low, close)

        # ta.momentum.RSIIndicator(close: pandas.core.series.Series, window: int = 14, fillna: bool= False)
        # vwap = ta.volume.VolumeWeightedAveragePrice(pd.Series(high), pd.Series(low), pd.Series(close), pd.Series(volume), 14, False).volume_weighted_average_price().iloc[-1]

        macd = ta.trend.MACD(pd.Series(close), 26, 12, 9, False).macd().iloc[-1]
        sma = ta.trend.SMAIndicator(pd.Series(close), 14, False).sma_indicator().iloc[-1]
        rsi = ta.momentum.RSIIndicator(pd.Series(close), 14, False).rsi().iloc[-1]
        sma_ha = ta.trend.SMAIndicator(pd.Series(ha_close), 14, False).sma_indicator().iloc[-1]
        rsi_p = ta.momentum.RSIIndicator(pd.Series(close), 14, False).rsi().iloc[-2]

        # crossover
        sma_20 = ta.trend.SMAIndicator(pd.Series(close), 20, False).sma_indicator().iloc[-1]
        sma_50 = ta.trend.SMAIndicator(pd.Series(close), 50, False).sma_indicator().iloc[-1]
        sma_20_p = ta.trend.SMAIndicator(pd.Series(close), 20, False).sma_indicator().iloc[-2]
        sma_50_p = ta.trend.SMAIndicator(pd.Series(close), 50, False).sma_indicator().iloc[-2]

        print("macd", macd)
        print("sma", sma)
        print("rsi", rsi)
        print("sma_ha", sma_ha)
        print("sma 20", sma_20)
        print("sma 50", sma_50)
        print("sma 20 p", sma_20_p)
        print("sma 50 p", sma_50_p)

        supertrend_val_total = pd.DataFrame(pta.supertrend(pd.Series(high), pd.Series(low), pd.Series(close), 10, 1))

        if supertrend_val_total.empty == False:
            sup = supertrend_val_total.iloc[:, 0]
            # print(sup)
            supertrend_val = sup.iloc[-1]
            # print(supertrend_val)
            supertrend_val_prev = sup.iloc[-2]
            # print(supertrend_val_prev)
        else:
            supertrend_val = 'nan'
        print("Supertrend: ", supertrend_val)
        print("Previous Supertrend", supertrend_val_prev)
        time.sleep(1)

    elif candle_formed == 1:
        if st == 0:
            # if rsi>40 and close[-1]>supertrend_val and (sma_20>sma_50 and sma_20_p<sma_50_p) and (rsi >= 50 and rsi_p <= 50):
            if rsi > 50:
                sl = float(close[-1]) - sl_point
                target = float(close[-1]) + target_point
                st = 1

                if tradeOption == 1:
                    oidentry = findStrikePriceATM(stock, "CE")
                else:
                    oidentry = placeOrder1(stock, "BUY", qty, "MARKET", 0, "regular", papertrading)  # equity

            elif rsi < 50:
                sl = float(close[-1]) + sl_point
                target = float(close[-1]) - target_point
                st = 2

                if tradeOption == 1:
                    oidentry = findStrikePriceATM(stock, "PE")
                else:
                    oidentry = placeOrder1(stock, "SELL", qty, "MARKET", 0, "regular", papertrading)  # equity
            else:
                print("No Entry Yet. Current Second", dt1.second)
                time.sleep(0.5)

        # IN BUY TRADE
        elif st == 1:
            if close[-1] <= sl:
                print('SL Hit')
                st = 0

                if tradeOption == 1:
                    oidexit = exitPosition(tradeCEoption)
                else:
                    oidexit = placeOrder1(stock, "SELL", qty, "MARKET", 0, "regular", papertrading)  # equity
            elif close[-1] >= target:
                print('Target hit')
                st = -1

                if tradeOption == 1:
                    oidexit = exitPosition(tradeCEoption)
                else:
                    oidexit = placeOrder1(stock, "SELL", qty, "MARKET", 0, "regular", papertrading)  # equity
            elif rsi < 50:
                st = 0

                if tradeOption == 1:
                    oidexit = exitPosition(tradeCEoption)
                else:
                    oidexit = placeOrder1(stock, "SELL", qty, "MARKET", 0, "regular", papertrading)  # equity
            else:
                print("In Buy Trade. No Exit Yet. Current Second", dt1.second)
                time.sleep(0.5)

        # Trailing
        if close[-1] > originalEntryPrice + for_every_x_point:
            originalEntryPrice = originalEntryPrice + for_every_x_point
            sl = sl + trail_by_y_point

        # IN SELL TRADE
        elif st == 2:
            if close[-1] >= sl:
                print('SL Hit')
                st = 0

                if tradeOption == 1:
                    oidexit = exitPosition(tradePEoption)
                else:
                    oidexit = placeOrder1(stock, "BUY", qty, "MARKET", 0, "regular", papertrading)  # equity
            elif close[-1] <= target:
                print('Target hit')
                st = -1

                if tradeOption == 1:
                    oidexit = exitPosition(tradePEoption)
                else:
                    oidexit = placeOrder1(stock, "BUY", qty, "MARKET", 0, "regular", papertrading)  # equity
            elif rsi > 50:
                st = 0

                if tradeOption == 1:
                    oidexit = exitPosition(tradePEoption)
                else:
                    oidexit = placeOrder1(stock, "BUY", qty, "MARKET", 0, "regular", papertrading)  # equity
            else:
                print("In Sell Trade. No Exit Yet. Current Second", dt1.second)
                time.sleep(0.5)

        # Trailing
        if close[-1] < originalEntryPrice - for_every_x_point:
            originalEntryPrice = originalEntryPrice - for_every_x_point
            sl = sl - trail_by_y_point

        # TIME EXIT
        if (dt1.hour >= 15 and dt1.minute >= 15):
            if st == 2:
                print("EOD Exit")
                # Exit Position
                if tradeOption == 1:
                    oidexit = exitPosition(tradePEoption)
                else:
                    oidexit = placeOrder1(stock, "BUY", qty, "MARKET", 0, "regular", papertrading)  # equity
            elif st == 1:
                print("EOD Exit")
                # Exit position
                if tradeOption == 1:
                    oidexit = exitPosition(tradeCEoption)
                else:
                    oidexit = placeOrder1(stock, "SELL", qty, "MARKET", 0, "regular", papertrading)  # equity
            print('End Of the Day')
            x = 2
            break

    else:
        print("Waiting for first candle to form. Current Second", dt1.second)
        time.sleep(0.5)

# ------------Saving the final lists in csv file------------------
tradesDF.to_csv("template_indicator.csv")
