#DISCLAIMER:
#1) This sample code is for learning purposes only.
#2) Always be very careful when dealing with codes in which you can place orders in your account.
#3) The actual results may or may not be similar to backtested results. The historical results do not guarantee any profits or losses in the future.
#4) You are responsible for any losses/profits that occur in your account in case you plan to take trades in your account.
#5) TFU and Aseem Singhal do not take any responsibility of you running these codes on your account and the corresponding profits and losses that might occur.
#6) The running of the code properly is dependent on a lot of factors such as internet, broker, what changes you have made, etc. So it is always better to keep checking the trades as technology error can come anytime.
#7) This is NOT a tip providing service/code.
#8) This is NOT a software. Its a tool that works as per the inputs given by you.
#9) Slippage is dependent on market conditions.
#10) Option trading and automatic API trading are subject to market risks

#https://buildmedia.readthedocs.org/media/pdf/technical-analysis-library-in-python/latest/technical-analysis-library-in-python.pdf


import time
import math
from datetime import datetime,timedelta
from pytz import timezone
import ta    # Python TA Lib
import pandas as pd
import pandas_ta as pta    # Pandas TA Libv
import requests
import os
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import helper_angel
from functools import reduce
def importLibrary():
    global angel_broker
    global helper
    global api_connect
    global breeze
    global alice
    global fyers
    global kc
    global api
    global xt
    global xt1


    if angel_broker == 1:
        import helper_angel as helper
        helper.login_trading()
        time.sleep(15)
        helper.login_historical()


#If you have any below brokers, then make it 1
angel_broker = 1


importLibrary()

#if you dont want to trade option, make below as 0
tradeOption = 1
stock = "NIFTY"
nifty_index = "NSE:MID150BEES-EQ"

if tradeOption == 1:
    checkInstrument = helper.getIndexSpot(stock)
else:
    checkInstrument = stock

timeFrame = 1
qty = 50
tradeCEoption = ""
tradePEoption = ""
papertrading = 0 #If paper trading is 0, then paper trading will be done. If paper trading is 1, then live trade
otm = 0
sl_point = 10
target_point = 10
originalEntryPrice = 0
for_every_x_point = 1
trail_by_y_point = 1

# order's details dataframe
tradesDF = pd.DataFrame(columns=["Date", "Symbol", "Direction", "Price", "Qty", "PaperTrading"])

x = 1
close=[]
opens=[]
high=[]
low=[]
volume=[]

st=0
# 0 means no trde, but want to enter.
# 1 means buy trade.
# 2 means sell trade.
# -1 no trade and dont want to enter.
candle_formed = 0
format_string = "%Y-%m-%dT%H:%M:%S%z"

historicalDataDict = {}

"""indexes_to_invest = ["NSE:NIFTYBEES","NSE:MID150BEES"]
funds_to_manage = 200000
parts = 3
tradeBook = pd.DataFrame(columns=['IndexName','high','buyPrice','investedAmount', 'sellPrice', 'entryFoundon', 'exitFoundon','percentGain','dayToProfitSinceEntry'])

def index_based_fund_management_backtesting():
    #get historical prices
    for index_name in indexes_to_invest:
        historicalDataDict[index_name] = helper_angel.getHistorical_old(index_name, 1440, 6000)
        historicalDataDict[index_name]['timestamp'] = pd.to_datetime(historicalDataDict[index_name]['timestamp']).dt.strftime('%Y-%m-%d')
        historicalDataDict[index_name].set_index('timestamp', inplace=True)
        historicalDataDict[index_name] = historicalDataDict[index_name].add_suffix(f'_{index_name}')

    combined_df = reduce(lambda left, right: pd.merge(left, right, left_index=True, right_index=True), historicalDataDict.values())

    




index_based_fund_management_backtesting()
"""

findingsDataFrame = pd.DataFrame(columns=['StockName','buyPrice', 'sellPrice', 'entryFoundon', 'exitFoundon','percentGain','dayToProfitSinceEntry','returns','indicator'])


historicalDataDict[nifty_index] = helper_angel.getHistorical_old(nifty_index, 1440, 6000)
data = historicalDataDict[nifty_index]
close = data['close'].to_numpy()
data = data[(data['timestamp'] > '2022-01-01') & (data['timestamp'] < '2023-01-01')]

scrip = nifty_index

findings = {}
prev_high_candle = data.iloc[0]

rsi = ta.momentum.RSIIndicator(pd.Series(close), 14, False).rsi()
for index, candle in data.iterrows():
    if candle['high'] > prev_high_candle['high']:
        prev_high_candle = candle
    if candle['low'] < prev_high_candle['high'] * 0.95:
        if scrip not in findings:
            findings[scrip] = [[candle, None, 1]]
        elif findings[scrip][-1][1] is not None:
            findings[scrip].append([candle, None, 1])
        elif candle['low'] <= findings[scrip][-1][0]['low'] * 0.95:
            findings[scrip].append([candle, None, findings[scrip][-1][2] + 1])
    if scrip in findings and ((rsi.loc[index] <= 70 and index > 1 and rsi.loc[index-1] > 70) or rsi.loc[index] >= 80 ) :
        for entryList in findings[scrip]:
            if entryList[1] is None and entryList[0]['high'] < candle['low']:
                entryList[1] = candle

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.expand_frame_repr', False)
total_capital_available = 200000
invest_val = 50000
invest_index = 0
index = 0
other_invested_val = 0




for scrip in findings.keys():
    for item in findings[scrip]:
        findingsDataFrame.loc[len(findingsDataFrame)] = [scrip, '', '', '', '', '', '' ,'','']
        buyCandle = item[0]
        sellCandle = item[1]
        if len(item) == 0:
            continue
        findingsDataFrame.loc[len(findingsDataFrame)-1]['buyPrice'] = buyCandle['low']
        findingsDataFrame.loc[len(findingsDataFrame)-1]['entryFoundon'] = datetime.strptime(buyCandle['timestamp'],format_string).strftime("%d/%m/%y")
        if sellCandle is not None:
            findingsDataFrame.loc[len(findingsDataFrame)-1]['percentGain'] = ((sellCandle['high'] - buyCandle['low']) / buyCandle['low']) * 100
            findingsDataFrame.loc[len(findingsDataFrame)-1]['dayToProfitSinceEntry'] = (datetime.strptime(sellCandle['timestamp'], format_string) - datetime.strptime(buyCandle['timestamp'], format_string)).days
            findingsDataFrame.loc[len(findingsDataFrame)-1]['exitFoundon'] = datetime.strptime(sellCandle['timestamp'],format_string).strftime("%d/%m/%y")
            findingsDataFrame.loc[len(findingsDataFrame)-1]['sellPrice'] = buyCandle['high']
            findingsDataFrame.loc[len(findingsDataFrame)-1]['returns'] = ((((findingsDataFrame.loc[len(findingsDataFrame)-1]['percentGain'])/100)+1) * (findingsDataFrame.loc[invest_index]['returns'] if item[2] == 1 and len(findingsDataFrame) > 1 else 50000))
            if item[2] == 1 and len(findingsDataFrame) > 1:
                invest_index = index
            index = index + 1
        findingsDataFrame.loc[len(findingsDataFrame)-1]['indicator'] = item[2]

print(findingsDataFrame.to_csv())


returns = pd.to_numeric(findingsDataFrame['returns'], errors='coerce').fillna(0).sum()
returns = findingsDataFrame[(findingsDataFrame['returns'] != "") & findingsDataFrame['indicator'] == 1].iloc[-1]['returns'] + findingsDataFrame[(findingsDataFrame['returns'] != "") & (findingsDataFrame['indicator'] != 1)]['returns'].sum()
print("returns: ",returns)
findingsDataFrame['indicator'] = findingsDataFrame['indicator'].apply(lambda x: 50000 if x != 1 else 0)
invested = findingsDataFrame['indicator'].sum() + 50000
print("invested: ",invested)
print("Percent Increase : ", ((returns-invested)/invested)*100)
        # print(pd.DataFrame(findingsDataFrame.loc[len(findingsDataFrame)-1]))

# Get today's date
today_date = datetime.now().date()
print(findingsDataFrame.to_csv())
# Format the date as dd/mm/yy
formatted_date = today_date.strftime('%d/%m/%y')




exit()
#------------Saving the final lists in csv file------------------
tradesDF.to_csv("template_indicator.csv")


