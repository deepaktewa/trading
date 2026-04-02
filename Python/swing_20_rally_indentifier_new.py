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

import warnings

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
import numpy as np
import helper_angel
from datetime import datetime
# import delivery_data
import threading
from yahooquery import Ticker
from datetime import datetime


aapl = Ticker('SYMPHONY')
aapl.p_company_360
file_lock = threading.Lock()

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
warnings.filterwarnings("ignore", category=FutureWarning)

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



# (Date of Rally Found, Date of Entry, Date of Exit, Days waited for Profit since Invested, Days waited for Profit since Rally Found)
rallyDetails = {}
historicalDataDict = {}
format_string = "%Y-%m-%dT%H:%M:%S%z"


def is_in_range(number, start, end):
    if start <= end:
        return start <= number <= end
    else:
        return end <= number <= start



# Rally Start, Rally End, Entry Candle, Exit Candle, entryValidTill, A, B
newRallyDetails = {}
def findStocksWith20PerRallyNew(historicalDataDict, scrip, historical_rally_data):
    scripData = historicalDataDict[scrip]
    firstGreenCandle = lastGreenCandle = None
    # Rally Start, Rally End, Entry, Exit
    newRallyDetails[scrip] = [[]]
    for candle in pd.DataFrame(scripData).iterrows():
        currentCandle = candle[1]
        for rally in newRallyDetails[scrip]:
            if len(rally) != 0 and rally[2] is None and currentCandle['low'] <= rally[0]['open']:
                rally[2] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and currentCandle['high'] >= rally[1]['close']:
                rally[3] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and currentCandle['low'] <= rally[0]['open']:
                rally[4] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and datetime.today().month == datetime.strptime(rally[2]['timestamp'],format_string).month  and float(currentCandle['low']) <= (float(rally[0]['open'])) * 0.82:
                rally[5] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and datetime.today().month == datetime.strptime(rally[2]['timestamp'],format_string).month and float(currentCandle['low']) <= (float(rally[0]['open'])) * 0.62:
                rally[6] = currentCandle
        if currentCandle['close'] > currentCandle['open']:
            if firstGreenCandle is None:
                firstGreenCandle = currentCandle
            else:
                lastGreenCandle = currentCandle
        elif firstGreenCandle is not None and lastGreenCandle is not None:
            if ((lastGreenCandle['high'] - firstGreenCandle['low']) / firstGreenCandle['low']) > 0.2:
                newRallyDetails[scrip].append([firstGreenCandle, lastGreenCandle, None, None, None, None, None])
            firstGreenCandle = lastGreenCandle = None
        else:
            firstGreenCandle = lastGreenCandle = None


def updateLatestTuple(name,mapData,scrip,index,value):
    mapData[scrip][-1] = mapData[scrip][-1][:index] + (value,) + mapData[scrip][-1][index+1:]





with open('/Users/tewani/Downloads/Trading - Hemant Jain/Super 45.txt', 'r') as file:
    file_content = file.read()

# Step 2: Split the content based on the comma
stocksSuper45 = []
stocksSuper45 = file_content.split(',')
stocksSuper45 = [stock.strip() + '-EQ' for stock in stocksSuper45]

with open('/Users/tewani/Downloads/Trading - Hemant Jain/Good 45.txt', 'r') as file:
    file_content = file.read()

# Step 2: Split the content based on the comma
stocksGood45 = file_content.split(',')
stocksGood45 = [stock.strip() + '-EQ' for stock in stocksGood45]

with open('/Users/tewani/Downloads/Trading - Hemant Jain/mylistS501.txt', 'r') as file:
    file_content = file.read()

# Step 2: Split the content based on the comma
stocksS45My = file_content.split(',')
stocksS45My = [stock.strip() + '-EQ' for stock in stocksS45My]

with open('/Users/tewani/Downloads/Trading - Hemant Jain/D_Super.txt', 'r') as file:
    file_content = file.read()

# Step 2: Split the content based on the comma
stocksDSuper = file_content.split(',')
stocksDSuper = [stock.strip() + '-EQ' for stock in stocksDSuper]

with open('/Users/tewani/Downloads/Trading - Hemant Jain/Good200.txt', 'r') as file:
    file_content = file.read()

# Step 2: Split the content based on the comma
good200 = file_content.split(',')
good200 = [stock.strip() + '-EQ' for stock in good200]


with open('/Users/tewani/Downloads/Trading - Hemant Jain/Hemant 200 Good stocks list Original.txt','r') as file:
    file_content = file.read()

    # Step 2: Split the content based on the comma
    h200 = file_content.split(',')
    h200 = [stock.strip() + '-EQ' for stock in h200]

df = pd.read_csv('/Users/tewani/Downloads/tradingResults/historical.csv')
if True:
    print("---------------- 20% ki rally ENTRY ----------------------")
    for key in rallyDetails.keys():
        for item in rallyDetails[key]:
            print(key, item)
    #good200.extend(h200)
    #h200.extend(stocksSuper45)
    #h200.extend(stocksGood45)
    for scrip in h200:
        print("=================>",scrip)
        if len(df[df['Stock_Name'] == scrip]) != 0:
            start_date = datetime.strptime(df[df['Stock_Name'] == scrip].sort_values(by="20_%_Rally_Trigger_Date").iloc[0]['20_%_Rally_Trigger_Date'],'%d/%m/%y')
            todays_date = datetime.strptime(datetime.now().date().strftime('%d-%m-%Y'),'%d-%m-%Y')
            get_data_for_days = (todays_date - start_date).days
        else:
            get_data_for_days = 600
        historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, get_data_for_days+2)
        findStocksWith20PerRallyNew(historicalDataDict, scrip, df)
        """ df = find_volume_spikes2(historicalDataDict[scrip], threshold=3.0)
        # Print the indices of spikes
        # Filter rows where a spike is detected
        spikes = df[df['spike']]
    
        # Print the timestamps and volumes of the spikes
        print("Timestamps and volumes of spikes for:",scrip)
        print(spikes[['timestamp', 'volume']]) """
        time.sleep(2)
        # print("---------------- 20% ki rally NEW ENTRY ----------------------")
        # for key in newRallyDetails.keys():
        key = scrip
        for item in newRallyDetails[key]:
            aEntry = ''
            bEntry = ''
            percentGain = dayToProfitSinceRally = dayToProfitSinceEntry = exitFoundon = rallyFoundon = entryFoundon = entryValidTill = ""
            if len(item) == 0:
                continue
            percentGain = ((item[1]['high'] - item[0]['low']) / item[0]['low']) * 100
            if item[3] is not None:
                dayToProfitSinceEntry = (datetime.strptime(item[3]['timestamp'], format_string) - datetime.strptime(item[2]['timestamp'], format_string)).days
                dayToProfitSinceRally = (datetime.strptime(item[3]['timestamp'], format_string) - datetime.strptime(item[0]['timestamp'], format_string)).days
                exitFoundon = datetime.strptime(item[3]['timestamp'],format_string).strftime("%d/%m/%y")
            rallyFoundon = datetime.strptime(item[0]['timestamp'],format_string).strftime("%d/%m/%y")
            if item[2] is not None:
                entryFoundon = datetime.strptime(item[2]['timestamp'],format_string).strftime("%d/%m/%y")
            if item[4] is not None:
                entryValidTill = datetime.strptime(item[4]['timestamp'],format_string).strftime("%d/%m/%y")
            if item[1] is not None:
                rallyExitOn = datetime.strptime(item[1]['timestamp'],format_string).strftime("%d/%m/%y")
            if item[5] is not None:
                aEntry = datetime.strptime(item[5]['timestamp'],format_string).strftime("%d/%m/%y")
            if item[6] is not None:
                bEntry = datetime.strptime(item[6]['timestamp'],format_string).strftime("%d/%m/%y")
            # additionalData = delivery_data.getCompleteData(rallyFoundon, rallyExitOn,key.replace('NSE:','').replace('-EQ',''))
            df = df[ ~((df['Stock_Name'] == str(key)) & (df['20_%_Rally_Trigger_Date'] == str(rallyFoundon)))]
                        # New row values as a list (make sure the order matches the DataFrame columns)
            new_row_values = [str(key), str(rallyFoundon), str(entryFoundon), str(exitFoundon), str(dayToProfitSinceEntry), str(dayToProfitSinceRally), str(percentGain), str(entryValidTill), str(aEntry), str(bEntry)]

            # Add new row to DataFrame
            df = df._append(pd.Series(new_row_values, index=df.columns), ignore_index=True)

    df.to_csv("")

exit()
