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


def importLibrary():
    global angel_broker
    global helper

    if angel_broker == 1:
        import helper_angel as helper
        helper.login_trading()
        time.sleep(15)
        helper.login_historical()


angel_broker = 1

warnings.filterwarnings("ignore", category=FutureWarning)
importLibrary()

close = []
opens = []
high = []
low = []
volume = []

candle_formed = 0


def getHistorical1(ticker, interval, duration):
    global api_connect

    return helper.getHistorical(ticker, interval, duration)


with open('/Users/tewani/Downloads/Trading - Hemant Jain/Super 45.txt', 'r') as file:
    file_content = file.read()

# Step 2: Split the content based on the comma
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
stocksGood200 = file_content.split(',')
stocksGood200 = [stock.strip() + '-EQ' for stock in stocksGood200]


column_names = ['Stock_Name','20_%_Rally_Trigger_Date','Entry_Point','Exit_Point','Days_Passed_since_Entry','Days_Passed_Since_Rally','Profit_Possible','Entry_Valid_till','A','B']
processed_stocks_df = pd.read_csv('allStocks.csv', sep='|', names = column_names)
processed_stocks_df.sort_values(by=['Stock_Name','20_%_Rally_Trigger_Date'], inplace=True, ascending=[True,False])
historicalDataDict = {}
allStocks = []

allStocks.extend(stocksSuper45)
allStocks.extend(stocksGood45)
allStocks.extend(stocksGood200)

for stockName in allStocks:
    if stockName in processed_stocks_df.keys():
        processed_stockName_df = processed_stocks_df[stockName]

    historicalDataDict[stockName] = helper_angel.getHistorical_old(stockName, 1440, 900)




rallyFoundFor = []
format_string = "%Y-%m-%dT%H:%M:%S%z"


def is_in_range(number, start, end):
    if start <= end:
        return start <= number <= end
    else:
        return end <= number <= start


# (Date of Rally Found, Date of Entry, Date of Exit, Days waited for Profit since Invested, Days waited for Profit since Rally Found)
rallyDetails = {}
# Entry Price, Exit Price, Entry Date, Exit Date, Profit, Total Days, Entry Done, Exit Done, A, B
smaEntryMap = {}
# Rally Start, Rally End, Entry Candle, Exit Candle, entryValidTill, A, B
newRallyDetails = {}




def findStocksWith20PerRallyNew(historicalDataDict, scrip):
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
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and datetime.today().month == datetime.strptime(rally[2]['timestamp'], format_string).month and float(currentCandle['low']) <= (float(rally[0]['open'])) * 0.82:
                rally[5] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and datetime.today().month == datetime.strptime(rally[2]['timestamp'], format_string).month and float(currentCandle['low']) <= (float(rally[0]['open'])) * 0.62:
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


def updateLatestTuple(name, mapData, scrip, index, value):
    mapData[scrip][-1] = mapData[scrip][-1][:index] + (value,) + mapData[scrip][-1][index + 1:]


def updateSmaEntryExit(latestEntryPrice, latestEntryDate, latestExitPrice, latestExitDate):
    if latestEntryPrice is not None:
        updateLatestTuple("EntryValue", smaEntryMap, scrip, 0, latestEntryPrice)
        updateLatestTuple("EntryDate", smaEntryMap, scrip, 2, latestEntryDate)
        updateLatestTuple("EntryDone", smaEntryMap, scrip, 6, True)
    if latestExitPrice is not None:
        updateLatestTuple("ExitValue", smaEntryMap, scrip, 1, latestExitPrice)
        updateLatestTuple("ExitDate", smaEntryMap, scrip, 3, latestExitDate)
        updateLatestTuple("ExitDone", smaEntryMap, scrip, 7, True)
        dayToProfitSinceEntry = (datetime.strptime(smaEntryMap[scrip][-1][3], '%d-%m-%Y') - datetime.strptime(
            smaEntryMap[scrip][-1][2], '%d-%m-%Y')).days
        updateLatestTuple("dayToProfitSinceEntry", smaEntryMap, scrip, 4, dayToProfitSinceEntry)
        perChange = (((smaEntryMap[scrip][-1][1] - smaEntryMap[scrip][-1][0]) / smaEntryMap[scrip][-1][0]) * 100)
        updateLatestTuple("perChange", smaEntryMap, scrip, 5, perChange)

smaEntriesNew = {}


def smaEntriesNew(historicalDataDict, scrip):
    data = historicalDataDict[scrip]
    opens = data['open'].to_numpy()
    high = data['high'].to_numpy()
    low = data['low'].to_numpy()
    close = data['close'].to_numpy()
    volume = data['volume'].to_numpy()
    timestamp = data['timestamp'].to_numpy()
    # ttime = data['date']

    # crossover
    sma_20 = ta.trend.SMAIndicator(pd.Series(close), 20, False).sma_indicator()
    sma_50 = ta.trend.SMAIndicator(pd.Series(close), 50, False).sma_indicator()
    sma_200 = ta.trend.SMAIndicator(pd.Series(close), 200, False).sma_indicator()

    for index, candle in data.iterrows():
        currentCandle = candle
        if (currentCandle['high'] + currentCandle['low']) / 2 <= pd.Series(sma_20).loc[index] < pd.Series(sma_50).loc[
            index] < pd.Series(sma_200).loc[index]:
            if scrip not in smaEntryMap:
                smaEntryMap[scrip] = [[None, None]]
            if smaEntryMap[scrip][-1][1] is None:
                smaEntryMap[scrip][-1][0] = candle
            else:
                smaEntryMap[scrip].append([candle, None])
        if scrip in smaEntryMap and (currentCandle['high'] + currentCandle['low']) / 2 >= pd.Series(sma_20).loc[index] > \
                pd.Series(sma_50).loc[index] > pd.Series(sma_200).loc[index]:
            for sma_entry_list in smaEntryMap[scrip]:
                if sma_entry_list[1] is None:
                    sma_entry_list[1] = candle

    if scrip in smaEntryMap:
        sma_entry_list = smaEntryMap[scrip]
        foundExit = False
        for sma_entry in sma_entry_list:
            entryPrice = str(sma_entry[0]['low'])
            if sma_entry[1] is not None:
                exitPrice = str(sma_entry[0]['close'])
                exitDate = str(datetime.fromisoformat(sma_entry[1]['timestamp'].split('+')[0]).strftime('%d-%m-%Y'))
                totalDaysPassed = str((datetime.fromisoformat(sma_entry[1]['timestamp']) - datetime.fromisoformat(
                    sma_entry[0]['timestamp'])).days)
                percentIncrease = str(((sma_entry[0]['close'] - sma_entry[0]['low']) / sma_entry[0]['low']) * 100)
                foundExit = True
            else:
                exitPrice = ''
                exitDate = ''
                totalDaysPassed = ''
                percentIncrease = ''
            entryDate = datetime.fromisoformat(sma_entry[0]['timestamp'].split('+')[0]).strftime('%d-%m-%Y')
            foundEntry = True

            if scrip not in smaEntryFInalMap:
                smaEntryFInalMap[scrip] = [
                    [scrip, entryPrice, exitPrice, entryDate, exitDate, totalDaysPassed, percentIncrease, foundEntry,
                     foundExit]]
            else:
                smaEntryFInalMap[scrip].append(
                    [scrip, entryPrice, exitPrice, entryDate, exitDate, totalDaysPassed, percentIncrease, foundEntry,
                     foundExit])


# Step 3: Trim any leading or trailing whitespace from each word and Step 4: Append `-EQ` to each word
smaEntryFInalMap = {}

if True:
    for scrip in stocksSuper45:
        historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 800)
        smaEntriesNew(historicalDataDict, scrip)
        # findStocksWith20PerRally(historicalDataDict, scrip)
        time.sleep(2)

    print("---------------- SMA ENTRY ----------------------")
    set1 = set()
    for scrip in smaEntryFInalMap:
        for item in smaEntryFInalMap[scrip]:
            if str(item) not in set1:
                set1.add(str(item))
                print(scrip, item)

if True:
    print("---------------- 20% ki rally ENTRY ----------------------")
    for key in rallyDetails.keys():
        for item in rallyDetails[key]:
            print(key, item)
    stocksGood200.extend(stocksSuper45)
    stocksGood200.extend(stocksGood45)
    for scrip in stocksGood200:
        print("=================>", scrip)
        historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 900)
        # smaEntries(historicalDataDict, scrip)
        findStocksWith20PerRallyNew(historicalDataDict, scrip)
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
                dayToProfitSinceEntry = (datetime.strptime(item[3]['timestamp'], format_string) - datetime.strptime(
                    item[2]['timestamp'], format_string)).days
                dayToProfitSinceRally = (datetime.strptime(item[3]['timestamp'], format_string) - datetime.strptime(
                    item[0]['timestamp'], format_string)).days
                exitFoundon = datetime.strptime(item[3]['timestamp'], format_string).strftime("%d-%m-%Y")
            rallyFoundon = datetime.strptime(item[0]['timestamp'], format_string).strftime("%d-%m-%Y")
            if item[2] is not None:
                entryFoundon = datetime.strptime(item[2]['timestamp'], format_string).strftime("%d-%m-%Y")
            if item[4] is not None:
                entryValidTill = datetime.strptime(item[4]['timestamp'], format_string).strftime("%d-%m-%Y")
            if item[1] is not None:
                rallyExitOn = datetime.strptime(item[1]['timestamp'], format_string).strftime("%d-%m-%Y")
            if item[5] is not None:
                aEntry = datetime.strptime(item[5]['timestamp'], format_string).strftime("%d-%m-%Y")
            if item[6] is not None:
                bEntry = datetime.strptime(item[6]['timestamp'], format_string).strftime("%d-%m-%Y")
            # additionalData = delivery_data.getCompleteData(rallyFoundon, rallyExitOn,key.replace('NSE:','').replace('-EQ',''))
            with file_lock:  # Ensure only one thread writes to the file at a time
                with open('/Users/tewani/Downloads/tradingResults/result20062024', 'a') as f:
                    f.write(str(key)
                            + "|"
                            + str(rallyFoundon)
                            + "|"
                            + str(entryFoundon)
                            + "|"
                            + str(exitFoundon)
                            + "|"
                            + str(dayToProfitSinceEntry)
                            + "|"
                            + str(dayToProfitSinceRally)
                            + "|"
                            + str(percentGain)
                            + "|"
                            + str(entryValidTill)
                            + "|"
                            + str(aEntry)
                            + "|"
                            + str(bEntry)
                            # +  str(additionalData)
                            + "|\n"
                            )
