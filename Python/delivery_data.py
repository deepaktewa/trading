import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from datetime import datetime
from nselib import capital_market

df = capital_market.bhav_copy_with_delivery("31-05-2024")
pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', 10)
# print(df[df['SYMBOL'] == "DVL"])

df1 = capital_market.price_volume_and_deliverable_position_data(symbol='AHLADA',period='6M')
df1['Date'] = pd.to_datetime(df1['Date'], format='%d-%b-%Y')
df1 = df1[(df1['Date'] >= '27-05-2024') & (df1['Date'] <= '28-05-2024')]
df1.set_index('Date', inplace=True)
print(df1)
print("==========================================")

df2 = capital_market.bulk_deal_data(from_date='27-05-2024',to_date='28-05-2024')
df2.columns = df2.columns.str.replace('ï»¿"', '').str.replace('"', '1')
# Convert 'QuantityTraded' to numeric by removing commas
df2['QuantityTraded'] = df2['QuantityTraded'].str.replace(',', '').astype(int)
df2['Date1'] = pd.to_datetime(df2['Date1'], format='%d-%b-%Y')
df2 = df2[df2['Symbol'] == 'AHLADA'][['Symbol', 'Buy/Sell', 'QuantityTraded', 'Date1']]

print(df2)
df2.set_index('Date1', inplace=True)
print(df2)
print("==========================================")


df2['QuantityTraded'] = df2.apply(lambda row: row['QuantityTraded'] * (1 if row['Buy/Sell'] == 'BUY' else -1), axis=1)
df3 = df2.groupby(['Symbol', 'Date1'])['QuantityTraded'].sum().reset_index()
df3.set_index('Date1', inplace=True)

print(df3)
print("==========================================")

# df3 = df2[['Buy/Sell','QuantityTraded','ï»¿"Date"']]
df1 = df1.merge(df3['QuantityTraded'],left_index=True, right_index=True )
print(df1[['ï»¿"Symbol"','QuantityTraded','%DlyQttoTradedQty']])

df2 = capital_market.block_deals_data(from_date='27-05-2024',to_date='28-05-2024')
# print(df2[df2['Symbol'] == 'AHLADA'])
# print("==========================================")


def getCompleteData(fromDate, toDate, symbol, actualDate = None):
    df1 = capital_market.price_volume_and_deliverable_position_data(symbol.replace(' 00:00:00',''),fromDate.replace(' 00:00:00',''), toDate)
    df1['Date'] = pd.to_datetime(df1['Date'], format='%d-%b-%Y')
    if actualDate is not None:
        df1 = df1[(df1['Date'] >= actualDate) & (df1['Date'] <= actualDate)]
    df1.set_index('Date', inplace=True)

    df2 = getbulkDealData(fromDate, toDate, symbol, actualDate)
    df2['QuantityTraded'] = df2.apply(lambda row: row['QuantityTraded'] * (1 if row['Buy/Sell'] == 'BUY' else -1), axis=1)
    df3 = df2.groupby(['Symbol', 'Date1'])['QuantityTraded'].sum().reset_index()
    df3.set_index('Date1', inplace=True)

    df4 = getBlockDealData(fromDate, toDate, symbol, actualDate)
    df4['QuantityTraded'] = df4.apply(lambda row: row['QuantityTraded'] * (1 if row['Buy/Sell'] == 'BUY' else -1), axis=1)
    df4 = df4.groupby(['Symbol', 'Date1'])['QuantityTraded'].sum().reset_index()
    df4.set_index('Date1', inplace=True)

    df1 = df1.merge(df3['QuantityTraded'],how='outer',left_index=True, right_index=True )
    df1.rename(columns={'QuantityTraded': 'BulkDealQuantityTraded'}, inplace=True)
    df1 = df1.merge(df4['QuantityTraded'],how='outer',left_index=True, right_index=True )
    df1.rename(columns={'QuantityTraded': 'BlockDealQuantityTraded'}, inplace=True)
    df1 = df1[['ï»¿"Symbol"','BulkDealQuantityTraded','BlockDealQuantityTraded' ,'%DlyQttoTradedQty']]
    df1.reset_index(inplace=True)
    # print(df1)
    return convertDfToString(df1)


def parse_date(date_str):
    # List of formats to try
    date_formats = ['%d-%b-%y', '%d-%b-%Y','%d-%B-%y', '%d-%B-%Y']
    for fmt in date_formats:
        try:
            # Return just the date part
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
        except AssertionError:
            continue
    # If no format matches, return pd.NaT
    return pd.NaT
def getbulkDealData(fromDate, toDate, symbol, actualDate = None):
    df2 = capital_market.bulk_deal_data(fromDate,toDate)
    df2.columns = df2.columns.str.replace('ï»¿"', '').str.replace('"', '1')
    # Convert 'QuantityTraded' to numeric by removing commas
    df2['QuantityTraded'] = df2['QuantityTraded'].str.replace(',', '').astype(int)
    df2['Date1'] = df2['Date1'].apply(parse_date)
    df2 = df2[df2['Symbol'] == symbol][['Symbol', 'Buy/Sell', 'QuantityTraded', 'Date1']]
    df2.set_index('Date1', inplace=True)
    return df2

def getBlockDealData(fromDate, toDate, symbol, actualDate = None):
    df2 = capital_market.block_deals_data(fromDate,toDate)
    df2.columns = df2.columns.str.replace('ï»¿"', '').str.replace('"', '1')
    # Convert 'QuantityTraded' to numeric by removing commas
    df2['QuantityTraded'] = df2['QuantityTraded'].str.replace(',', '').astype(int)
    df2['Date1'] = df2['Date1'].apply(parse_date)
    df2 = df2[df2['Symbol'] == symbol][['Symbol', 'Buy/Sell', 'QuantityTraded', 'Date1']]
    df2.set_index('Date1', inplace=True)
    return df2

print("--------------------------------------------------------------")

def convertDfToString(df):
    columnNames = df.columns.to_list()
    result = ""
    rowNum = 0
    while rowNum < len(df):
        row = df.iloc[rowNum]
        result = result + " / "
        for columnName in columnNames:
            result = result + columnName + ":" + str(row[columnName]) + " , "
        rowNum += 1
    return result

print(getCompleteData(fromDate='23-08-2022', toDate='16-12-2022',symbol='ABB'))