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
from ta.utils import dropna
from ta.volatility import BollingerBands
from ta.trend import SMAIndicator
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
from gspread_pandas import Spread
from gspread_pandas.conf import get_config
from oauth2client.service_account import ServiceAccountCredentials
from collections import defaultdict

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


# data = getHistorical1(checkInstrument, timeFrame, 1)

stocksGood200 = ['NSE:AAVAS-EQ', 'NSE:ABB-EQ', 'NSE:ABBOTINDIA-EQ', 'NSE:ABCAPITAL-EQ', 'NSE:ACC-EQ',
                 'NSE:AEGISCHEM-EQ',
                 'NSE:AIAENG-EQ', 'NSE:AJANTPHARM-EQ', 'NSE:AKZOINDIA-EQ', 'NSE:ALKEM-EQ', 'NSE:ALKYLAMINE-EQ',
                 'NSE:AMARAJABAT-EQ', 'NSE:AMBUJACEM-EQ', 'NSE:ANDHRAPET-EQ', 'NSE:ANGELONE-EQ', 'NSE:APARINDS-EQ',
                 'NSE:APLAPOLLO-EQ', 'NSE:APLLTD-EQ', 'NSE:ASIANPAINT-EQ', 'NSE:ASTRAL-EQ', 'NSE:ATGL-EQ',
                 'NSE:ATUL-EQ',
                 'NSE:AUBANK-EQ', 'NSE:AUROPHARMA-EQ', 'NSE:AVANTIFEED-EQ', 'NSE:AXISBANK-EQ', 'NSE:BAJAJ-AUTO-EQ',
                 'NSE:BAJAJCON-EQ', 'NSE:BAJAJFINSV-EQ', 'NSE:BAJAJHLDNG-EQ', 'NSE:BAJFINANCE-EQ', 'NSE:BALAMINES-EQ',
                 'NSE:BALKRISIND-EQ', 'NSE:BALRAMCHIN-EQ', 'NSE:BANKBARODA-EQ', 'NSE:BANKINDIA-EQ', 'NSE:BASF-EQ',
                 'NSE:BAYERCROP-EQ', 'NSE:BCG-EQ', 'NSE:BEL-EQ', 'NSE:BEPL-EQ', 'NSE:BERGEPAINT-EQ', 'NSE:BFINVEST-EQ',
                 'NSE:BSOFT-EQ', 'NSE:CAMS-EQ', 'NSE:CANBK-EQ', 'NSE:CANFINHOME-EQ', 'NSE:CAPLIPOINT-EQ',
                 'NSE:CARBORUNIV-EQ',
                 'NSE:CASTROLIND-EQ', 'NSE:CDSL-EQ', 'NSE:CENTURYPLY-EQ', 'NSE:CHOLAFIN-EQ', 'NSE:CHOLAHLDNG-EQ',
                 'NSE:CIPLA-EQ', 'NSE:CLEAN-EQ', 'NSE:COALINDIA-EQ', 'NSE:COCHINSHIP-EQ', 'NSE:COFORGE-EQ',
                 'NSE:COLPAL-EQ',
                 'NSE:CONSOFINVT-EQ', 'NSE:CONSOFINVT-EQ', 'NSE:COROMANDEL-EQ', 'NSE:CRISIL-EQ', 'NSE:CROMPTON-EQ',
                 'NSE:CSBBANK-EQ', 'NSE:CUB-EQ', 'NSE:CUMMINSIND-EQ', 'NSE:CYIENT-EQ', 'NSE:DABUR-EQ', 'NSE:DCBBANK-EQ',
                 'NSE:DCMSHRIRAM-EQ', 'NSE:DEEPAKNTR-EQ', 'NSE:DHANUKA-EQ', 'NSE:DIVISLAB-EQ', 'NSE:DRREDDY-EQ',
                 'NSE:DVL-EQ',
                 'NSE:ECLERX-EQ', 'NSE:EDELWEISS-EQ', 'NSE:EICHERMOT-EQ', 'NSE:EIDPARRY-EQ', 'NSE:EMAMILTD-EQ',
                 'NSE:ENDURANCE-EQ', 'NSE:EPL-EQ', 'NSE:EQUITAS-EQ', 'NSE:EQUITASBNK-EQ', 'NSE:ERIS-EQ',
                 'NSE:ESCORTS-EQ',
                 'NSE:EXIDEIND-EQ', 'NSE:FDC-EQ', 'NSE:FEDERALBNK-EQ', 'NSE:FINCABLES-EQ', 'NSE:FINPIPE-EQ',
                 'NSE:FSL-EQ',
                 'NSE:GAEL-EQ', 'NSE:GALAXYSURF-EQ', 'NSE:GHCL-EQ', 'NSE:GILLETTE-EQ', 'NSE:GLAND-EQ', 'NSE:GLAXO-EQ',
                 'NSE:GLS-EQ', 'NSE:GNFC-EQ', 'NSE:GODFRYPHLP-EQ', 'NSE:GODREJCP-EQ', 'NSE:GPIL-EQ', 'NSE:GRANULES-EQ',
                 'NSE:GRINDWELL-EQ', 'NSE:GSPL-EQ', 'NSE:GUJGASLTD-EQ', 'NSE:GULFOILLUB-EQ', 'NSE:HAL-EQ',
                 'NSE:HAVELLS-EQ',
                 'NSE:HCLTECH-EQ', 'NSE:HDFC-EQ', 'NSE:HDFCAMC-EQ', 'NSE:HDFCAMC-EQ', 'NSE:HDFCBANK-EQ',
                 'NSE:HDFCLIFE-EQ',
                 'NSE:HEIDELBERG-EQ', 'NSE:HEROMOTOCO-EQ', 'NSE:HFCL-EQ', 'NSE:HGS-EQ', 'NSE:HIL-EQ',
                 'NSE:HINDUNILVR-EQ',
                 'NSE:HINDZINC-EQ', 'NSE:HONAUT-EQ', 'NSE:HUDCO-EQ', 'NSE:IBULHSGFIN-EQ', 'NSE:ICICIBANK-EQ',
                 'NSE:ICICIGI-EQ',
                 'NSE:IDBI-EQ', 'NSE:IEX-EQ', 'NSE:IGL-EQ', 'NSE:IGPL-EQ', 'NSE:IIFL-EQ', 'NSE:IIFLSEC-EQ',
                 'NSE:IIFLSEC-EQ',
                 'NSE:IIFLWAM-EQ', 'NSE:INDIAMART-EQ', 'NSE:INDIANB-EQ', 'NSE:INDUSINDBK-EQ', 'NSE:INEOSSTYRO-EQ',
                 'NSE:INFY-EQ', 'NSE:INTELLECT-EQ', 'NSE:IOB-EQ', 'NSE:IOLCP-EQ', 'NSE:IPCALAB-EQ', 'NSE:IRCTC-EQ',
                 'NSE:IRFC-EQ', 'NSE:ISEC-EQ', 'NSE:ITC-EQ', 'NSE:J&KBANK-EQ', 'NSE:JBCHEPHARM-EQ', 'NSE:JINDALPHOT-EQ',
                 'NSE:JINDALPOLY-EQ', 'NSE:JMFINANCIL-EQ', 'NSE:JPOLYINVST-EQ', 'NSE:JSLHISAR-EQ', 'NSE:KAJARIACER-EQ',
                 'NSE:KANSAINER-EQ', 'NSE:KARURVYSYA-EQ', 'NSE:KCP-EQ', 'NSE:KEI-EQ', 'NSE:KIMS-EQ', 'NSE:KIOCL-EQ',
                 'NSE:KIRLFER-EQ', 'NSE:KIRLOSIND-EQ', 'NSE:KIRLOSIND-EQ', 'NSE:KOTAKBANK-EQ', 'NSE:KPRMILL-EQ',
                 'NSE:KRBL-EQ',
                 'NSE:KSCL-EQ', 'NSE:KSL-EQ', 'NSE:KTKBANK-EQ', 'NSE:L&TFH-EQ', 'NSE:LALPATHLAB-EQ',
                 'NSE:LGBBROSLTD-EQ',
                 'NSE:LICHSGFIN-EQ', 'NSE:LINDEINDIA-EQ', 'NSE:LTI-EQ', 'NSE:LTTS-EQ', 'NSE:LUXIND-EQ',
                 'NSE:MAHABANK-EQ',
                 'NSE:MAITHANALL-EQ', 'NSE:MANALIPETC-EQ', 'NSE:MANAPPURAM-EQ', 'NSE:MARICO-EQ', 'NSE:MARKSANS-EQ',
                 'NSE:MASTEK-EQ', 'NSE:MAZDOCK-EQ', 'NSE:METROPOLIS-EQ', 'NSE:MFSL-EQ', 'NSE:MFSL-EQ', 'NSE:MGL-EQ',
                 'NSE:MINDTREE-EQ', 'NSE:MOL-EQ', 'NSE:MOTILALOFS-EQ', 'NSE:MPHASIS-EQ', 'NSE:MUTHOOTFIN-EQ',
                 'NSE:NAM-INDIA-EQ', 'NSE:NAM-INDIA-EQ', 'NSE:NAVINFLUOR-EQ', 'NSE:NBCC-EQ', 'NSE:NESTLEIND-EQ',
                 'NSE:NMDC-EQ',
                 'NSE:OFSS-EQ', 'NSE:ORIENTCEM-EQ', 'NSE:PAGEIND-EQ', 'NSE:PANAMAPET-EQ', 'NSE:PCBL-EQ',
                 'NSE:PERSISTENT-EQ',
                 'NSE:PETRONET-EQ', 'NSE:PFC-EQ', 'NSE:PFIZER-EQ', 'NSE:PGHH-EQ', 'NSE:PIDILITIND-EQ', 'NSE:PIIND-EQ',
                 'NSE:PNB-EQ', 'NSE:PNBGILTS-EQ', 'NSE:PNBHOUSING-EQ', 'NSE:POLYCAB-EQ', 'NSE:POLYPLEX-EQ',
                 'NSE:PRINCEPIPE-EQ', 'NSE:RADICO-EQ', 'NSE:RATNAMANI-EQ', 'NSE:RECLTD-EQ', 'NSE:REDINGTON-EQ',
                 'NSE:RELAXO-EQ', 'NSE:REPCOHOME-EQ', 'NSE:RITES-EQ', 'NSE:SANOFI-EQ', 'NSE:SBICARD-EQ',
                 'NSE:SBILIFE-EQ',
                 'NSE:SBIN-EQ', 'NSE:SCHAEFFLER-EQ', 'NSE:SFL-EQ', 'NSE:SHARDACROP-EQ', 'NSE:SHREECEM-EQ',
                 'NSE:SHRIRAMCIT-EQ',
                 'NSE:SHYAMMETL-EQ', 'NSE:SJVN-EQ', 'NSE:SKFINDIA-EQ', 'NSE:SONACOMS-EQ', 'NSE:SONATSOFTW-EQ',
                 'NSE:SOTL-EQ',
                 'NSE:SRF-EQ', 'NSE:SRTRANSFIN-EQ', 'NSE:SUMICHEM-EQ', 'NSE:SUNDARMFIN-EQ', 'NSE:SUNDRMFAST-EQ',
                 'NSE:SUNTV-EQ', 'NSE:SUPPETRO-EQ', 'NSE:SUPRAJIT-EQ', 'NSE:SUPREMEIND-EQ', 'NSE:SUULD-EQ',
                 'NSE:SUVENPHAR-EQ',
                 'NSE:TANLA-EQ', 'NSE:TATAELXSI-EQ', 'NSE:TATAMETALI-EQ', 'NSE:TCS-EQ', 'NSE:TECHM-EQ',
                 'NSE:THYROCARE-EQ',
                 'NSE:TINPLATE-EQ', 'NSE:TIRUMALCHM-EQ', 'NSE:TRITURBINE-EQ', 'NSE:TRIVENI-EQ', 'NSE:TTKPRESTIG-EQ',
                 'NSE:UCOBANK-EQ', 'NSE:ULTRACEMCO-EQ', 'NSE:UNIONBANK-EQ', 'NSE:UTIAMC-EQ', 'NSE:UTIAMC-EQ',
                 'NSE:VAIBHAVGBL-EQ', 'NSE:VENKEYS-EQ', 'NSE:VGUARD-EQ', 'NSE:VHL-EQ', 'NSE:VINATIORGA-EQ',
                 'NSE:VLSFINANCE-EQ', 'NSE:VOLTAS-EQ', 'NSE:VSTIND-EQ', 'NSE:WELCORP-EQ', 'NSE:WHIRLPOOL-EQ',
                 'NSE:WIPRO-EQ']
stocksSuper45 = ['NSE:HDFCBANK-EQ', 'NSE:ICICIBANK-EQ', 'NSE:AXISBANK-EQ', 'NSE:KOTAKBANK-EQ', 'NSE:HDFC-EQ',
                 'NSE:BAJFINANCE-EQ', 'NSE:ICICIGI-EQ', 'NSE:HDFCLIFE-EQ', 'NSE:BAJAJFINSV-EQ', 'NSE:ICICIPRULI-EQ',
                 'NSE:HDFCAMC-EQ', 'NSE:NAM_INDIA-EQ', 'NSE:PGHH-EQ', 'NSE:MARICO-EQ', 'NSE:COLPAL-EQ',
                 'NSE:HINDUNILVR-EQ', 'NSE:BAJAJHLDNG-EQ', 'NSE:DABUR-EQ', 'NSE:NESTLEIND-EQ', 'NSE:ITC-EQ',
                 'NSE:ASIANPAINT-EQ', 'NSE:BERGEPAINT-EQ', 'NSE:KANSAINER-EQ', 'NSE:AKZOINDIA-EQ', 'NSE:TITAN-EQ',
                 'NSE:BATAINDIA-EQ', 'NSE:PAGEIND-EQ', 'NSE:WHIRLPOOL-EQ', 'NSE:HAVELLS-EQ', 'NSE:TCS-EQ',
                 'NSE:INFY-EQ', 'NSE:HCLTECH-EQ', 'NSE:WIPRO-EQ', 'NSE:ABBOTINDIA-EQ', 'NSE:GLAXO-EQ', 'NSE:SANOFI-EQ',
                 'NSE:PFIZER-EQ', 'NSE:PIDILITIND-EQ', 'NSE:GILLETTE-EQ', 'NSE:NIFTYBEES-EQ', 'NSE:BANKBEES-EQ',
                 'NSE:AXISBANK-EQ', 'NSE:BAJAJ_AUTO-EQ', 'NSE:UTLTRACEMCO-EQ', 'NSE:AMBUJACEM-EQ']
stocks = ['NSE:AMBUJACEM-EQ']
historicalDataDict = {}
orbDetailsTempDict = {}
orbDetailsTempDefinition = ["greenHigh", "greenLow", "redHigh", "redLow", "greenFound", "redFound", "SL_1", "SL_2",
                            "ExpProfit_1", "ExpRisk_1", "ExpProfit_2", "ExpRisk_2", "RRR_1", "RRR_2", "Y_High", "Y_Low"]
orbDetailsDict = {}
breakOutDict = {}

dt1 = datetime.now()
z = 1
done = []
# get historical data of all stocks
# todo : add logic for Live data as well

rallyFoundFor = []
format_string = "%Y-%m-%dT%H:%M:%S%z"


def is_in_range(number, start, end):
    if start <= end:
        return start <= number <= end
    else:
        return end <= number <= start


# (Date of Rally Found, Date of Entry, Date of Exit, Days waited for Profit since Invested, Days waited for Profit since Rally Found)
rallyDetails = {}


def findStocksWith20PerRally(historicalDataDict, scrip):
    scripData = historicalDataDict[scrip]
    firstGreenCandle = None
    lastGreenCandle = None
    firstGreenCandle_pb = None
    lastGreenCandle_pb = None

    firstAndLastCandleFound = False
    firstAndLastCandleWasFound = False
    entryTime = exitTime = None
    for candle in pd.DataFrame(scripData).iterrows():
        candle = candle[1]
        candleOpenPrice = candle['open']
        candleClosePrice = candle['close']
        candleHighPrice = candle['high']
        candleLowPrice = candle['low']

        if firstAndLastCandleWasFound:
            if entryTime == None:
                if is_in_range(firstGreenCandle_pb['open'], candleLowPrice, candleHighPrice) or is_in_range(
                        firstGreenCandle_pb['low'], candleLowPrice, candleHighPrice):
                    entryTime = candle['timestamp']
                    rallyFoundFor.append("------------- Profit Booking Initiated ---------------------")
                    rallyFoundFor.append(scrip + " " + str(entryTime))
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:1] + (
                        datetime.strptime(entryTime, format_string).strftime("%d-%m-%Y"),) + rallyDetails[scrip][-1][2:]
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:6] + (
                        datetime.strptime(entryTime, format_string).strftime("%d-%m-%Y"),) + rallyDetails[scrip][-1][7:]
            elif (not entryTime == None) and exitTime == None:
                if is_in_range(lastGreenCandle_pb['close'], candleLowPrice, candleHighPrice) or is_in_range(
                        lastGreenCandle_pb['high'], candleLowPrice, candleHighPrice):
                    exitTime = candle['timestamp']
                    rallyFoundFor.append("------------- Profit Booking Made ---------------------")
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:2] + (
                        datetime.strptime(exitTime, format_string).strftime("%d-%m-%Y"),) + rallyDetails[scrip][-1][3:]
                    dayToProfitSinceEntry = (datetime.strptime(exitTime, format_string) - datetime.strptime(entryTime,
                                                                                                            format_string)).days
                    dayToProfitSinceRallyFound = (datetime.strptime(exitTime, format_string) - datetime.strptime(
                        firstGreenCandle_pb['timestamp'], format_string)).days
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:3] + (dayToProfitSinceEntry,) + \
                                              rallyDetails[scrip][-1][4:]
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:4] + (dayToProfitSinceRallyFound,) + \
                                              rallyDetails[scrip][-1][5:]
                    rallyFoundFor.append(
                        scrip + " " + str(entryTime) + " " + str(exitTime) + " " + str(dayToProfitSinceEntry) + str(
                            dayToProfitSinceRallyFound))
                    firstAndLastCandleWasFound = False
                if candleLowPrice < firstGreenCandle_pb['open']:
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:6] + (
                        datetime.strptime(candle['timestamp'], format_string).strftime("%d-%m-%Y"),) + \
                                              rallyDetails[scrip][
                                                  -1][7:]

        if candleClosePrice > candleOpenPrice:
            if firstGreenCandle is None:
                firstGreenCandle = candle
            else:
                lastGreenCandle = candle
                firstAndLastCandleFound = True
        elif not firstAndLastCandleFound:
            firstGreenCandle = lastGreenCandle = None
        else:
            if ((lastGreenCandle['high'] - firstGreenCandle['low']) / firstGreenCandle['low']) > 0.2:
                percentGain = ((lastGreenCandle['high'] - firstGreenCandle['low']) / firstGreenCandle['low']) * 100
                statement = "20% ki rally Found on : " + firstGreenCandle[
                    'timestamp'] + " for stock :" + scrip + " Percentage movement : " + str(percentGain)
                firstAndLastCandleWasFound = True
                firstGreenCandle_pb = firstGreenCandle
                lastGreenCandle_pb = lastGreenCandle
                entryTime = exitTime = None
                rallyFoundFor.append(statement)
                if scrip not in rallyDetails:
                    rallyDetails[scrip] = [(None, None, None, None, None, None, None)]
                else:
                    rallyDetails[scrip].append((None, None, None, None, None, None, None))
                rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:0] + (
                    datetime.strptime(firstGreenCandle['timestamp'], format_string).strftime("%d-%m-%Y"),) + \
                                          rallyDetails[scrip][-1][1:]
                rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:5] + (percentGain.__round__(2),)
            firstGreenCandle = lastGreenCandle = None
            firstAndLastCandleFound = False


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
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and currentCandle['high'] >= rally[1][
                'close']:
                rally[3] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and currentCandle['low'] <= rally[0][
                'open']:
                rally[4] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[
                3] is None and datetime.today().month == datetime.strptime(rally[2]['timestamp'],
                                                                           format_string).month and float(
                currentCandle['low']) <= (float(rally[0]['open'])) * 0.82:
                rally[5] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[
                3] is None and datetime.today().month == datetime.strptime(rally[2]['timestamp'],
                                                                           format_string).month and float(
                currentCandle['low']) <= (float(rally[0]['open'])) * 0.62:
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


def smaEntries(historicalDataDict, scrip):
    data = historicalDataDict[scrip]
    opens = data['open'].to_numpy()
    high = data['high'].to_numpy()
    low = data['low'].to_numpy()
    close = data['close'].to_numpy()
    volume = data['volume'].to_numpy()
    timestamp = data['timestamp'].to_numpy()
    # ttime = data['date']

    # crossover
    envelope_factor = 0.10
    timestamp_data = pd.Series(timestamp)
    currentPrice_low = pd.Series(low)
    currentPrice_high = pd.Series(high)
    sma_20 = ta.trend.SMAIndicator(pd.Series(close), 20, False).sma_indicator()
    sma_50 = ta.trend.SMAIndicator(pd.Series(close), 50, False).sma_indicator()
    sma_200 = ta.trend.SMAIndicator(pd.Series(close), 200, False).sma_indicator()
    envelope_high = sma_200 * (1 + envelope_factor)
    envelope_low = sma_200 * (1 - envelope_factor)

    i = 200
    latestEntryPrice = None
    latestEntryDate = None
    latestExitPrice = None
    latestExitDate = None

    while i < pd.Series(currentPrice_low).size:
        # print("At Location", timestamp_data.iloc[i])
        if scrip not in smaEntryMap:
            smaEntryMap[scrip] = [(None, None, None, None, None, None, None, None)]
        if (pd.Series(currentPrice_low).iloc[i] <= pd.Series(envelope_low).iloc[i] < pd.Series(sma_20).iloc[i] <
                pd.Series(sma_50).iloc[i] < pd.Series(sma_200).iloc[i]):
            #         if (smaEntryMap[scrip][-1][0] is None) or (smaEntryMap[scrip][-1][0] is not None and smaEntryMap[scrip][-1][1] is not None):
            if (smaEntryMap[scrip][-1][6] is True):
                smaEntryMap[scrip].append((None, None, None, None, None, None, None, None))
            if smaEntryMap[scrip][-1][6] is not True:
                latestEntryPrice = pd.Series(currentPrice_low).iloc[i]
                latestEntryDate = pd.Series(timestamp_data).iloc[i]
        elif (smaEntryMap[scrip][-1][6] is True and pd.Series(currentPrice_high).iloc[i] >=
              pd.Series(envelope_high).iloc[i] > pd.Series(sma_20).iloc[i] > pd.Series(sma_50).iloc[i] >
              pd.Series(sma_200).iloc[i]):
            # if smaEntryMap[scrip][-1] is not None and smaEntryMap[scrip][-1][0] is not None and smaEntryMap[scrip][-1][1] is None:
            if smaEntryMap[scrip][-1] is not None and smaEntryMap[scrip][-1][7] is not True:
                latestExitPrice = pd.Series(currentPrice_high).iloc[i]
                latestExitDate = pd.Series(timestamp_data).iloc[i]
        else:
            if latestEntryPrice is not None and smaEntryMap[scrip][-1][6] is not True:
                updateSmaEntryExit(latestEntryPrice,
                                   datetime.fromisoformat(latestEntryDate.split('+')[0]).strftime('%d-%m-%Y'), None,
                                   None)
            if latestExitPrice is not None and smaEntryMap[scrip][-1][7] is not True and smaEntryMap[scrip][-1][
                6] is True:
                updateSmaEntryExit(latestEntryPrice,
                                   datetime.fromisoformat(latestEntryDate.split('+')[0]).strftime('%d-%m-%Y'),
                                   latestExitPrice,
                                   datetime.fromisoformat(latestExitDate.split('+')[0]).strftime('%d-%m-%Y'))
                latestEntryPrice = None
                latestEntryDate = None
                latestExitPrice = None
                latestExitDate = None
        if i + 1 >= pd.Series(currentPrice_low).size:
            if latestEntryDate is not None:
                latestEntryDate = datetime.fromisoformat(latestEntryDate.split('+')[0]).strftime('%d-%m-%Y')
            if latestExitDate is not None:
                latestExitDate = datetime.fromisoformat(latestExitDate.split('+')[0]).strftime('%d-%m-%Y')
            updateSmaEntryExit(latestEntryPrice, latestEntryDate, latestExitPrice, latestExitDate)
        i += 1


smaEntriesNew = {}

findingsDataFrame = pd.DataFrame(
    columns=['StockName', 'buyPrice', 'sellPrice', 'entryFoundon', 'exitFoundon', 'percentGain',
             'dayToProfitSinceEntry'])


def bollinger_band_strategy(historicalDataDict, scrip):
    data = historicalDataDict[scrip]
    indicator_bb = BollingerBands(close=data["close"], window=200, window_dev=2)
    # Add Bollinger Bands features
    data['bb_bbm'] = indicator_bb.bollinger_mavg()
    data['bb_bbh'] = indicator_bb.bollinger_hband()
    data['bb_bbl'] = indicator_bb.bollinger_lband()

    findings = {}
    for index, candle in data.iterrows():
        if candle['close'] < pd.Series(data['bb_bbl']).loc[index]:
            if scrip not in findings:
                findings[scrip] = [[candle, None]]
            elif findings[scrip][-1][-1] is not None:
                findings[scrip].append([candle, None])

        if scrip in findings and candle['high'] >= pd.Series(data['bb_bbh']).loc[index]:
            if findings[scrip][-1][-1] is None:
                findings[scrip][-1][-1] = candle

    pd.set_option('display.max_columns', None)
    pd.set_option('display.max_rows', None)
    pd.set_option('display.expand_frame_repr', False)
    for scrip in findings.keys():
        for item in findings[scrip]:
            findingsDataFrame.loc[len(findingsDataFrame)] = [scrip, '', '', '', '', '', '']
            buyCandle = item[0]
            sellCandle = item[1]
            if len(item) == 0:
                continue
            findingsDataFrame.loc[len(findingsDataFrame) - 1]['buyPrice'] = buyCandle['low']
            findingsDataFrame.loc[len(findingsDataFrame) - 1]['entryFoundon'] = datetime.strptime(
                buyCandle['timestamp'], format_string).strftime("%y/%m/%d")
            if sellCandle is not None:
                findingsDataFrame.loc[len(findingsDataFrame) - 1]['percentGain'] = ((sellCandle['high'] - buyCandle[
                    'low']) / buyCandle['low']) * 100
                findingsDataFrame.loc[len(findingsDataFrame) - 1]['dayToProfitSinceEntry'] = (
                        datetime.strptime(sellCandle['timestamp'], format_string) - datetime.strptime(
                    buyCandle['timestamp'], format_string)).days
                findingsDataFrame.loc[len(findingsDataFrame) - 1]['exitFoundon'] = datetime.strptime(
                    sellCandle['timestamp'], format_string).strftime("%y/%m/%d")
                findingsDataFrame.loc[len(findingsDataFrame) - 1]['sellPrice'] = buyCandle['high']
            # print(pd.DataFrame(findingsDataFrame.loc[len(findingsDataFrame)-1]))


# Get today's date
today_date = datetime.now().date()

# Format the date as dd/mm/yy
formatted_date = today_date.strftime('%d/%m/%y')

# incomplete
""" def super_strategy(historicalDataDict, stocksToProcess):
    newRallyDetails = {pd.DataFrame(columns=['Stock_Name','20_%_Rally_Trigger_Date','Entry_Point','Exit_Point','Days_Passed_since_Entry','Days_Passed_Since_Rally','Profit_Possible','Entry_Valid_till','A','B','Last_Processed'])}
    findings = {[]}
    for scrip in stocksToProcess:
        if scrip not in newRallyDetails:
            historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 900)
        else:
            historical_data_for_days = (today_date - newRallyDetails[scrip]['Last_Processed']).days
            if historical_data_for_days > 1:
                historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, historical_data_for_days + 10)

        for candle in pd.DataFrame(historicalDataDict[scrip]).iterrows():
            currentCandle = candle[1]
            for rally in newRallyDetails[scrip]:
                if len(rally) != 0 and rally['Entry_Point'] is None and currentCandle['low'] <= rally[0]['open']:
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

                    entryFoundon = firstGreenCandle['timestamp'].strftime('%d/%m/%y')

                    newRallyDetails['details'].append
                    if scrip not in newRallyDetails:
                        newRallyDetails[scrip] = pd.DataFrame()
                    else:
                        newRallyDetails[scrip].append([firstGreenCandle, lastGreenCandle])
                firstGreenCandle = lastGreenCandle = None
            else:
                firstGreenCandle = lastGreenCandle = None



    aEntry = ''
    bEntry = ''
    percentGain = dayToProfitSinceRally = dayToProfitSinceEntry = exitFoundon = rallyFoundon = entryFoundon = entryValidTill = ""
    if len(item) == 0:
        continue
    percentGain = ((item[1]['high'] - item[0]['low']) / item[0]['low']) * 100
    if item[3] is not None:
        dayToProfitSinceEntry = (datetime.strptime(item[3]['timestamp'], format_string) - datetime.strptime(item[2]['timestamp'], format_string)).days
        dayToProfitSinceRally = (datetime.strptime(item[3]['timestamp'], format_string) - datetime.strptime(item[0]['timestamp'], format_string)).days
        exitFoundon = datetime.strptime(item[3]['timestamp'],format_string).strftime("%d-%m-%Y")
    rallyFoundon = datetime.strptime(item[0]['timestamp'],format_string).strftime("%d-%m-%Y")
    if item[2] is not None:
        entryFoundon = datetime.strptime(item[2]['timestamp'],format_string).strftime("%d-%m-%Y")
    if item[4] is not None:
        entryValidTill = datetime.strptime(item[4]['timestamp'],format_string).strftime("%d-%m-%Y")
    if item[1] is not None:
        rallyExitOn = datetime.strptime(item[1]['timestamp'],format_string).strftime("%d-%m-%Y")
    if item[5] is not None:
        aEntry = datetime.strptime(item[5]['timestamp'],format_string).strftime("%d-%m-%Y")
    if item[6] is not None:
        bEntry = datetime.strptime(item[6]['timestamp'],format_string).strftime("%d-%m-%Y")





    data = historicalDataDict[scrip]


    firstGreenCandle = lastGreenCandle = None
    # Rally Start, Rally End, Entry, Exit
    newRallyDetails[scrip] = pd.DataFrame(columns=['Stock_Name','20_%_Rally_Trigger_Date','Entry_Point','Exit_Point','Days_Passed_since_Entry','Days_Passed_Since_Rally','Profit_Possible','Entry_Valid_till','A','B'])
    for candle in pd.DataFrame(data).iterrows():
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

    findings = {}
    for index, candle in data.iterrows():
        if candle['close'] < pd.Series(data['bb_bbl']).loc[index]:
            if scrip not in findings:
                findings[scrip] = [[candle, None]]
            elif findings[scrip][-1][-1] is not None:
                findings[scrip].append([candle, None])

        if scrip in findings and candle['high'] >= pd.Series(data['bb_bbh']).loc[index]:
            if findings[scrip][-1][-1] is None:
                findings[scrip][-1][-1] = candle

    pd.set_option('display.max_columns', None)
    pd.set_option('display.max_rows', None)
    pd.set_option('display.expand_frame_repr', False)
    for scrip in findings.keys():
        for item in findings[scrip]:
            findingsDataFrame.loc[len(findingsDataFrame)] = [scrip, '', '', '', '', '', '' ]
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
            # print(pd.DataFrame(findingsDataFrame.loc[len(findingsDataFrame)-1]))
"""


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


# Function to find volume spikes
def find_volume_spikes(df, volume_column='volume', threshold=2.0):
    # Calculate the rate of change
    df['rate_of_change'] = np.diff(df[volume_column], prepend=np.nan) / df[volume_column].shift(1)

    # Identify spikes based on the threshold
    df['spike'] = df['rate_of_change'] > threshold

    return df


def find_volume_spikes2(df, volume_column='volume', window=20, threshold=2):
    # Calculate the rolling mean and standard deviation
    df['rolling_mean'] = df[volume_column].rolling(window=window).mean()
    df['rolling_std'] = df[volume_column].rolling(window=window).std()

    # Identify spikes based on the threshold
    df['spike'] = (df[volume_column] > (df['rolling_mean'] + threshold * df['rolling_std']))

    return df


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
from ta.utils import dropna
from ta.volatility import BollingerBands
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


# data = getHistorical1(checkInstrument, timeFrame, 1)

stocksGood200 = ['NSE:AAVAS-EQ', 'NSE:ABB-EQ', 'NSE:ABBOTINDIA-EQ', 'NSE:ABCAPITAL-EQ', 'NSE:ACC-EQ',
                 'NSE:AEGISCHEM-EQ',
                 'NSE:AIAENG-EQ', 'NSE:AJANTPHARM-EQ', 'NSE:AKZOINDIA-EQ', 'NSE:ALKEM-EQ', 'NSE:ALKYLAMINE-EQ',
                 'NSE:AMARAJABAT-EQ', 'NSE:AMBUJACEM-EQ', 'NSE:ANDHRAPET-EQ', 'NSE:ANGELONE-EQ', 'NSE:APARINDS-EQ',
                 'NSE:APLAPOLLO-EQ', 'NSE:APLLTD-EQ', 'NSE:ASIANPAINT-EQ', 'NSE:ASTRAL-EQ', 'NSE:ATGL-EQ',
                 'NSE:ATUL-EQ',
                 'NSE:AUBANK-EQ', 'NSE:AUROPHARMA-EQ', 'NSE:AVANTIFEED-EQ', 'NSE:AXISBANK-EQ', 'NSE:BAJAJ-AUTO-EQ',
                 'NSE:BAJAJCON-EQ', 'NSE:BAJAJFINSV-EQ', 'NSE:BAJAJHLDNG-EQ', 'NSE:BAJFINANCE-EQ', 'NSE:BALAMINES-EQ',
                 'NSE:BALKRISIND-EQ', 'NSE:BALRAMCHIN-EQ', 'NSE:BANKBARODA-EQ', 'NSE:BANKINDIA-EQ', 'NSE:BASF-EQ',
                 'NSE:BAYERCROP-EQ', 'NSE:BCG-EQ', 'NSE:BEL-EQ', 'NSE:BEPL-EQ', 'NSE:BERGEPAINT-EQ', 'NSE:BFINVEST-EQ',
                 'NSE:BSOFT-EQ', 'NSE:CAMS-EQ', 'NSE:CANBK-EQ', 'NSE:CANFINHOME-EQ', 'NSE:CAPLIPOINT-EQ',
                 'NSE:CARBORUNIV-EQ',
                 'NSE:CASTROLIND-EQ', 'NSE:CDSL-EQ', 'NSE:CENTURYPLY-EQ', 'NSE:CHOLAFIN-EQ', 'NSE:CHOLAHLDNG-EQ',
                 'NSE:CIPLA-EQ', 'NSE:CLEAN-EQ', 'NSE:COALINDIA-EQ', 'NSE:COCHINSHIP-EQ', 'NSE:COFORGE-EQ',
                 'NSE:COLPAL-EQ',
                 'NSE:CONSOFINVT-EQ', 'NSE:CONSOFINVT-EQ', 'NSE:COROMANDEL-EQ', 'NSE:CRISIL-EQ', 'NSE:CROMPTON-EQ',
                 'NSE:CSBBANK-EQ', 'NSE:CUB-EQ', 'NSE:CUMMINSIND-EQ', 'NSE:CYIENT-EQ', 'NSE:DABUR-EQ', 'NSE:DCBBANK-EQ',
                 'NSE:DCMSHRIRAM-EQ', 'NSE:DEEPAKNTR-EQ', 'NSE:DHANUKA-EQ', 'NSE:DIVISLAB-EQ', 'NSE:DRREDDY-EQ',
                 'NSE:DVL-EQ',
                 'NSE:ECLERX-EQ', 'NSE:EDELWEISS-EQ', 'NSE:EICHERMOT-EQ', 'NSE:EIDPARRY-EQ', 'NSE:EMAMILTD-EQ',
                 'NSE:ENDURANCE-EQ', 'NSE:EPL-EQ', 'NSE:EQUITAS-EQ', 'NSE:EQUITASBNK-EQ', 'NSE:ERIS-EQ',
                 'NSE:ESCORTS-EQ',
                 'NSE:EXIDEIND-EQ', 'NSE:FDC-EQ', 'NSE:FEDERALBNK-EQ', 'NSE:FINCABLES-EQ', 'NSE:FINPIPE-EQ',
                 'NSE:FSL-EQ',
                 'NSE:GAEL-EQ', 'NSE:GALAXYSURF-EQ', 'NSE:GHCL-EQ', 'NSE:GILLETTE-EQ', 'NSE:GLAND-EQ', 'NSE:GLAXO-EQ',
                 'NSE:GLS-EQ', 'NSE:GNFC-EQ', 'NSE:GODFRYPHLP-EQ', 'NSE:GODREJCP-EQ', 'NSE:GPIL-EQ', 'NSE:GRANULES-EQ',
                 'NSE:GRINDWELL-EQ', 'NSE:GSPL-EQ', 'NSE:GUJGASLTD-EQ', 'NSE:GULFOILLUB-EQ', 'NSE:HAL-EQ',
                 'NSE:HAVELLS-EQ',
                 'NSE:HCLTECH-EQ', 'NSE:HDFC-EQ', 'NSE:HDFCAMC-EQ', 'NSE:HDFCAMC-EQ', 'NSE:HDFCBANK-EQ',
                 'NSE:HDFCLIFE-EQ',
                 'NSE:HEIDELBERG-EQ', 'NSE:HEROMOTOCO-EQ', 'NSE:HFCL-EQ', 'NSE:HGS-EQ', 'NSE:HIL-EQ',
                 'NSE:HINDUNILVR-EQ',
                 'NSE:HINDZINC-EQ', 'NSE:HONAUT-EQ', 'NSE:HUDCO-EQ', 'NSE:IBULHSGFIN-EQ', 'NSE:ICICIBANK-EQ',
                 'NSE:ICICIGI-EQ',
                 'NSE:IDBI-EQ', 'NSE:IEX-EQ', 'NSE:IGL-EQ', 'NSE:IGPL-EQ', 'NSE:IIFL-EQ', 'NSE:IIFLSEC-EQ',
                 'NSE:IIFLSEC-EQ',
                 'NSE:IIFLWAM-EQ', 'NSE:INDIAMART-EQ', 'NSE:INDIANB-EQ', 'NSE:INDUSINDBK-EQ', 'NSE:INEOSSTYRO-EQ',
                 'NSE:INFY-EQ', 'NSE:INTELLECT-EQ', 'NSE:IOB-EQ', 'NSE:IOLCP-EQ', 'NSE:IPCALAB-EQ', 'NSE:IRCTC-EQ',
                 'NSE:IRFC-EQ', 'NSE:ISEC-EQ', 'NSE:ITC-EQ', 'NSE:J&KBANK-EQ', 'NSE:JBCHEPHARM-EQ', 'NSE:JINDALPHOT-EQ',
                 'NSE:JINDALPOLY-EQ', 'NSE:JMFINANCIL-EQ', 'NSE:JPOLYINVST-EQ', 'NSE:JSLHISAR-EQ', 'NSE:KAJARIACER-EQ',
                 'NSE:KANSAINER-EQ', 'NSE:KARURVYSYA-EQ', 'NSE:KCP-EQ', 'NSE:KEI-EQ', 'NSE:KIMS-EQ', 'NSE:KIOCL-EQ',
                 'NSE:KIRLFER-EQ', 'NSE:KIRLOSIND-EQ', 'NSE:KIRLOSIND-EQ', 'NSE:KOTAKBANK-EQ', 'NSE:KPRMILL-EQ',
                 'NSE:KRBL-EQ',
                 'NSE:KSCL-EQ', 'NSE:KSL-EQ', 'NSE:KTKBANK-EQ', 'NSE:L&TFH-EQ', 'NSE:LALPATHLAB-EQ',
                 'NSE:LGBBROSLTD-EQ',
                 'NSE:LICHSGFIN-EQ', 'NSE:LINDEINDIA-EQ', 'NSE:LTI-EQ', 'NSE:LTTS-EQ', 'NSE:LUXIND-EQ',
                 'NSE:MAHABANK-EQ',
                 'NSE:MAITHANALL-EQ', 'NSE:MANALIPETC-EQ', 'NSE:MANAPPURAM-EQ', 'NSE:MARICO-EQ', 'NSE:MARKSANS-EQ',
                 'NSE:MASTEK-EQ', 'NSE:MAZDOCK-EQ', 'NSE:METROPOLIS-EQ', 'NSE:MFSL-EQ', 'NSE:MFSL-EQ', 'NSE:MGL-EQ',
                 'NSE:MINDTREE-EQ', 'NSE:MOL-EQ', 'NSE:MOTILALOFS-EQ', 'NSE:MPHASIS-EQ', 'NSE:MUTHOOTFIN-EQ',
                 'NSE:NAM-INDIA-EQ', 'NSE:NAM-INDIA-EQ', 'NSE:NAVINFLUOR-EQ', 'NSE:NBCC-EQ', 'NSE:NESTLEIND-EQ',
                 'NSE:NMDC-EQ',
                 'NSE:OFSS-EQ', 'NSE:ORIENTCEM-EQ', 'NSE:PAGEIND-EQ', 'NSE:PANAMAPET-EQ', 'NSE:PCBL-EQ',
                 'NSE:PERSISTENT-EQ',
                 'NSE:PETRONET-EQ', 'NSE:PFC-EQ', 'NSE:PFIZER-EQ', 'NSE:PGHH-EQ', 'NSE:PIDILITIND-EQ', 'NSE:PIIND-EQ',
                 'NSE:PNB-EQ', 'NSE:PNBGILTS-EQ', 'NSE:PNBHOUSING-EQ', 'NSE:POLYCAB-EQ', 'NSE:POLYPLEX-EQ',
                 'NSE:PRINCEPIPE-EQ', 'NSE:RADICO-EQ', 'NSE:RATNAMANI-EQ', 'NSE:RECLTD-EQ', 'NSE:REDINGTON-EQ',
                 'NSE:RELAXO-EQ', 'NSE:REPCOHOME-EQ', 'NSE:RITES-EQ', 'NSE:SANOFI-EQ', 'NSE:SBICARD-EQ',
                 'NSE:SBILIFE-EQ',
                 'NSE:SBIN-EQ', 'NSE:SCHAEFFLER-EQ', 'NSE:SFL-EQ', 'NSE:SHARDACROP-EQ', 'NSE:SHREECEM-EQ',
                 'NSE:SHRIRAMCIT-EQ',
                 'NSE:SHYAMMETL-EQ', 'NSE:SJVN-EQ', 'NSE:SKFINDIA-EQ', 'NSE:SONACOMS-EQ', 'NSE:SONATSOFTW-EQ',
                 'NSE:SOTL-EQ',
                 'NSE:SRF-EQ', 'NSE:SRTRANSFIN-EQ', 'NSE:SUMICHEM-EQ', 'NSE:SUNDARMFIN-EQ', 'NSE:SUNDRMFAST-EQ',
                 'NSE:SUNTV-EQ', 'NSE:SUPPETRO-EQ', 'NSE:SUPRAJIT-EQ', 'NSE:SUPREMEIND-EQ', 'NSE:SUULD-EQ',
                 'NSE:SUVENPHAR-EQ',
                 'NSE:TANLA-EQ', 'NSE:TATAELXSI-EQ', 'NSE:TATAMETALI-EQ', 'NSE:TCS-EQ', 'NSE:TECHM-EQ',
                 'NSE:THYROCARE-EQ',
                 'NSE:TINPLATE-EQ', 'NSE:TIRUMALCHM-EQ', 'NSE:TRITURBINE-EQ', 'NSE:TRIVENI-EQ', 'NSE:TTKPRESTIG-EQ',
                 'NSE:UCOBANK-EQ', 'NSE:ULTRACEMCO-EQ', 'NSE:UNIONBANK-EQ', 'NSE:UTIAMC-EQ', 'NSE:UTIAMC-EQ',
                 'NSE:VAIBHAVGBL-EQ', 'NSE:VENKEYS-EQ', 'NSE:VGUARD-EQ', 'NSE:VHL-EQ', 'NSE:VINATIORGA-EQ',
                 'NSE:VLSFINANCE-EQ', 'NSE:VOLTAS-EQ', 'NSE:VSTIND-EQ', 'NSE:WELCORP-EQ', 'NSE:WHIRLPOOL-EQ',
                 'NSE:WIPRO-EQ']
stocksSuper45 = ['NSE:HDFCBANK-EQ', 'NSE:ICICIBANK-EQ', 'NSE:AXISBANK-EQ', 'NSE:KOTAKBANK-EQ', 'NSE:HDFC-EQ',
                 'NSE:BAJFINANCE-EQ', 'NSE:ICICIGI-EQ', 'NSE:HDFCLIFE-EQ', 'NSE:BAJAJFINSV-EQ', 'NSE:ICICIPRULI-EQ',
                 'NSE:HDFCAMC-EQ', 'NSE:NAM_INDIA-EQ', 'NSE:PGHH-EQ', 'NSE:MARICO-EQ', 'NSE:COLPAL-EQ',
                 'NSE:HINDUNILVR-EQ', 'NSE:BAJAJHLDNG-EQ', 'NSE:DABUR-EQ', 'NSE:NESTLEIND-EQ', 'NSE:ITC-EQ',
                 'NSE:ASIANPAINT-EQ', 'NSE:BERGEPAINT-EQ', 'NSE:KANSAINER-EQ', 'NSE:AKZOINDIA-EQ', 'NSE:TITAN-EQ',
                 'NSE:BATAINDIA-EQ', 'NSE:PAGEIND-EQ', 'NSE:WHIRLPOOL-EQ', 'NSE:HAVELLS-EQ', 'NSE:TCS-EQ',
                 'NSE:INFY-EQ', 'NSE:HCLTECH-EQ', 'NSE:WIPRO-EQ', 'NSE:ABBOTINDIA-EQ', 'NSE:GLAXO-EQ', 'NSE:SANOFI-EQ',
                 'NSE:PFIZER-EQ', 'NSE:PIDILITIND-EQ', 'NSE:GILLETTE-EQ', 'NSE:NIFTYBEES-EQ', 'NSE:BANKBEES-EQ',
                 'NSE:AXISBANK-EQ', 'NSE:BAJAJ_AUTO-EQ', 'NSE:UTLTRACEMCO-EQ', 'NSE:AMBUJACEM-EQ']
stocks = ['NSE:AMBUJACEM-EQ']
historicalDataDict = {}
orbDetailsTempDict = {}
orbDetailsTempDefinition = ["greenHigh", "greenLow", "redHigh", "redLow", "greenFound", "redFound", "SL_1", "SL_2",
                            "ExpProfit_1", "ExpRisk_1", "ExpProfit_2", "ExpRisk_2", "RRR_1", "RRR_2", "Y_High", "Y_Low"]
orbDetailsDict = {}
breakOutDict = {}

dt1 = datetime.now()
z = 1
done = []
# get historical data of all stocks
# todo : add logic for Live data as well

rallyFoundFor = []
format_string = "%Y-%m-%dT%H:%M:%S%z"


def is_in_range(number, start, end):
    if start <= end:
        return start <= number <= end
    else:
        return end <= number <= start


# (Date of Rally Found, Date of Entry, Date of Exit, Days waited for Profit since Invested, Days waited for Profit since Rally Found)
rallyDetails = {}


def findStocksWith20PerRally(historicalDataDict, scrip):
    scripData = historicalDataDict[scrip]
    firstGreenCandle = None
    lastGreenCandle = None
    firstGreenCandle_pb = None
    lastGreenCandle_pb = None

    firstAndLastCandleFound = False
    firstAndLastCandleWasFound = False
    entryTime = exitTime = None
    for candle in pd.DataFrame(scripData).iterrows():
        candle = candle[1]
        candleOpenPrice = candle['open']
        candleClosePrice = candle['close']
        candleHighPrice = candle['high']
        candleLowPrice = candle['low']

        if firstAndLastCandleWasFound:
            if entryTime == None:
                if is_in_range(firstGreenCandle_pb['open'], candleLowPrice, candleHighPrice) or is_in_range(
                        firstGreenCandle_pb['low'], candleLowPrice, candleHighPrice):
                    entryTime = candle['timestamp']
                    rallyFoundFor.append("------------- Profit Booking Initiated ---------------------")
                    rallyFoundFor.append(scrip + " " + str(entryTime))
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:1] + (
                        datetime.strptime(entryTime, format_string).strftime("%d-%m-%Y"),) + rallyDetails[scrip][-1][2:]
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:6] + (
                        datetime.strptime(entryTime, format_string).strftime("%d-%m-%Y"),) + rallyDetails[scrip][-1][7:]
            elif (not entryTime == None) and exitTime == None:
                if is_in_range(lastGreenCandle_pb['close'], candleLowPrice, candleHighPrice) or is_in_range(
                        lastGreenCandle_pb['high'], candleLowPrice, candleHighPrice):
                    exitTime = candle['timestamp']
                    rallyFoundFor.append("------------- Profit Booking Made ---------------------")
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:2] + (
                        datetime.strptime(exitTime, format_string).strftime("%d-%m-%Y"),) + rallyDetails[scrip][-1][3:]
                    dayToProfitSinceEntry = (datetime.strptime(exitTime, format_string) - datetime.strptime(entryTime,
                                                                                                            format_string)).days
                    dayToProfitSinceRallyFound = (datetime.strptime(exitTime, format_string) - datetime.strptime(
                        firstGreenCandle_pb['timestamp'], format_string)).days
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:3] + (dayToProfitSinceEntry,) + \
                                              rallyDetails[scrip][-1][4:]
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:4] + (dayToProfitSinceRallyFound,) + \
                                              rallyDetails[scrip][-1][5:]
                    rallyFoundFor.append(
                        scrip + " " + str(entryTime) + " " + str(exitTime) + " " + str(dayToProfitSinceEntry) + str(
                            dayToProfitSinceRallyFound))
                    firstAndLastCandleWasFound = False
                if candleLowPrice < firstGreenCandle_pb['open']:
                    rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:6] + (
                        datetime.strptime(candle['timestamp'], format_string).strftime("%d-%m-%Y"),) + \
                                              rallyDetails[scrip][
                                                  -1][7:]

        if candleClosePrice > candleOpenPrice:
            if firstGreenCandle is None:
                firstGreenCandle = candle
            else:
                lastGreenCandle = candle
                firstAndLastCandleFound = True
        elif not firstAndLastCandleFound:
            firstGreenCandle = lastGreenCandle = None
        else:
            if ((lastGreenCandle['high'] - firstGreenCandle['low']) / firstGreenCandle['low']) > 0.2:
                percentGain = ((lastGreenCandle['high'] - firstGreenCandle['low']) / firstGreenCandle['low']) * 100
                statement = "20% ki rally Found on : " + firstGreenCandle[
                    'timestamp'] + " for stock :" + scrip + " Percentage movement : " + str(percentGain)
                firstAndLastCandleWasFound = True
                firstGreenCandle_pb = firstGreenCandle
                lastGreenCandle_pb = lastGreenCandle
                entryTime = exitTime = None
                rallyFoundFor.append(statement)
                if scrip not in rallyDetails:
                    rallyDetails[scrip] = [(None, None, None, None, None, None, None)]
                else:
                    rallyDetails[scrip].append((None, None, None, None, None, None, None))
                rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:0] + (
                    datetime.strptime(firstGreenCandle['timestamp'], format_string).strftime("%d-%m-%Y"),) + \
                                          rallyDetails[scrip][-1][1:]
                rallyDetails[scrip][-1] = rallyDetails[scrip][-1][:5] + (percentGain.__round__(2),)
            firstGreenCandle = lastGreenCandle = None
            firstAndLastCandleFound = False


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
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and currentCandle['high'] >= rally[1][
                'close']:
                rally[3] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[3] is None and currentCandle['low'] <= rally[0][
                'open']:
                rally[4] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[
                3] is None and datetime.today().month == datetime.strptime(rally[2]['timestamp'],
                                                                           format_string).month and float(
                currentCandle['low']) <= (float(rally[0]['open'])) * 0.82:
                rally[5] = currentCandle
            if len(rally) != 0 and rally[2] is not None and rally[
                3] is None and datetime.today().month == datetime.strptime(rally[2]['timestamp'],
                                                                           format_string).month and float(
                currentCandle['low']) <= (float(rally[0]['open'])) * 0.62:
                rally[6] = currentCandle
        if currentCandle['close'] > currentCandle['open']:
            if firstGreenCandle is None:
                firstGreenCandle = currentCandle
            else:
                lastGreenCandle = currentCandle
        elif firstGreenCandle is not None and lastGreenCandle is not None:
            if ((lastGreenCandle['high'] - firstGreenCandle['low']) / firstGreenCandle['low']) > 0.19:
                newRallyDetails[scrip].append(
                    [firstGreenCandle, lastGreenCandle, None, None, None, None, None, scripData.iloc[-1]])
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


def smaEntries(historicalDataDict, scrip):
    data = historicalDataDict[scrip]
    opens = data['open'].to_numpy()
    high = data['high'].to_numpy()
    low = data['low'].to_numpy()
    close = data['close'].to_numpy()
    volume = data['volume'].to_numpy()
    timestamp = data['timestamp'].to_numpy()
    # ttime = data['date']

    # crossover
    envelope_factor = 0.10
    timestamp_data = pd.Series(timestamp)
    currentPrice_low = pd.Series(low)
    currentPrice_high = pd.Series(high)
    sma_20 = ta.trend.SMAIndicator(pd.Series(close), 20, False).sma_indicator()
    sma_50 = ta.trend.SMAIndicator(pd.Series(close), 50, False).sma_indicator()
    sma_200 = ta.trend.SMAIndicator(pd.Series(close), 200, False).sma_indicator()
    envelope_high = sma_200 * (1 + envelope_factor)
    envelope_low = sma_200 * (1 - envelope_factor)

    i = 200
    latestEntryPrice = None
    latestEntryDate = None
    latestExitPrice = None
    latestExitDate = None

    while i < pd.Series(currentPrice_low).size:
        # print("At Location", timestamp_data.iloc[i])
        if scrip not in smaEntryMap:
            smaEntryMap[scrip] = [(None, None, None, None, None, None, None, None)]
        if (pd.Series(currentPrice_low).iloc[i] <= pd.Series(envelope_low).iloc[i] < pd.Series(sma_20).iloc[i] <
                pd.Series(sma_50).iloc[i] < pd.Series(sma_200).iloc[i]):
            #         if (smaEntryMap[scrip][-1][0] is None) or (smaEntryMap[scrip][-1][0] is not None and smaEntryMap[scrip][-1][1] is not None):
            if (smaEntryMap[scrip][-1][6] is True):
                smaEntryMap[scrip].append((None, None, None, None, None, None, None, None))
            if smaEntryMap[scrip][-1][6] is not True:
                latestEntryPrice = pd.Series(currentPrice_low).iloc[i]
                latestEntryDate = pd.Series(timestamp_data).iloc[i]
        elif (smaEntryMap[scrip][-1][6] is True and pd.Series(currentPrice_high).iloc[i] >=
              pd.Series(envelope_high).iloc[i] > pd.Series(sma_20).iloc[i] > pd.Series(sma_50).iloc[i] >
              pd.Series(sma_200).iloc[i]):
            # if smaEntryMap[scrip][-1] is not None and smaEntryMap[scrip][-1][0] is not None and smaEntryMap[scrip][-1][1] is None:
            if smaEntryMap[scrip][-1] is not None and smaEntryMap[scrip][-1][7] is not True:
                latestExitPrice = pd.Series(currentPrice_high).iloc[i]
                latestExitDate = pd.Series(timestamp_data).iloc[i]
        else:
            if latestEntryPrice is not None and smaEntryMap[scrip][-1][6] is not True:
                updateSmaEntryExit(latestEntryPrice,
                                   datetime.fromisoformat(latestEntryDate.split('+')[0]).strftime('%d-%m-%Y'), None,
                                   None)
            if latestExitPrice is not None and smaEntryMap[scrip][-1][7] is not True and smaEntryMap[scrip][-1][
                6] is True:
                updateSmaEntryExit(latestEntryPrice,
                                   datetime.fromisoformat(latestEntryDate.split('+')[0]).strftime('%d-%m-%Y'),
                                   latestExitPrice,
                                   datetime.fromisoformat(latestExitDate.split('+')[0]).strftime('%d-%m-%Y'))
                latestEntryPrice = None
                latestEntryDate = None
                latestExitPrice = None
                latestExitDate = None
        if i + 1 >= pd.Series(currentPrice_low).size:
            if latestEntryDate is not None:
                latestEntryDate = datetime.fromisoformat(latestEntryDate.split('+')[0]).strftime('%d-%m-%Y')
            if latestExitDate is not None:
                latestExitDate = datetime.fromisoformat(latestExitDate.split('+')[0]).strftime('%d-%m-%Y')
            updateSmaEntryExit(latestEntryPrice, latestEntryDate, latestExitPrice, latestExitDate)
        i += 1


smaEntriesNew = {}

findingsDataFrame = pd.DataFrame(
    columns=['StockName', 'buyPrice', 'sellPrice', 'entryFoundon', 'exitFoundon', 'percentGain',
             'dayToProfitSinceEntry'])

higlowDf = pd.DataFrame(
    columns=['StockName', 'buyPrice', 'sellPrice', 'entryFoundon', 'exitFoundon',
             'percentGain', 'dayToProfitSinceEntry', 'current_from_target']
)
def high_low_52wk_strategy(historicalDataDict, scrip):

    data = historicalDataDict[scrip].copy()

    # Ensure timestamp is datetime
    data['timestamp'] = pd.to_datetime(data['timestamp'])

    # Sort by timestamp
    data = data.sort_values('timestamp')

    # Determine 52-week cutoff
    last_ts = data['timestamp'].iloc[-1]
    cutoff_ts = last_ts - pd.Timedelta(weeks=52)

    # Apply trim only if dataset is larger than 52 weeks
    filtered_data = data[data['timestamp'] >= cutoff_ts]

    # If dataset has fewer candles than required (approx 260 trading days), keep full dataset
    # if len(filtered_data) < 200:  # 200 is safe threshold for 52 weeks of trading days
    # filtered_data = data

    # Finally replace original data
    data = filtered_data

    global_min_low = data['low'].min()
    global_max_high = data['high'].max()
    # All indices where the global minimum low was touched
    min_idxs = data.index[data['low'] <= global_min_low]

    # All indices where the global maximum high was touched
    max_idxs = data.index[data['high'] >= global_max_high]

    last_close = data['close'].iloc[-1]  # For current_from_target

    for min_idx in min_idxs:
        buy_row = data.loc[min_idx]
        buy_price = buy_row['low']
        entry_ts = buy_row['timestamp']
        entryFoundon = entry_ts.strftime("%y/%m/%d")

        # Find the first max after this min
        later_max_idxs = [idx for idx in max_idxs if idx > min_idx]

        # Default: open pattern (no exit yet)
        sell_price = ""
        exitFoundon = ""
        percent_gain = None
        dayToProfitSinceEntry = None
        current_from_target = None

        if later_max_idxs:
            high_idx = later_max_idxs[0]  # first max after this min
            sell_row = data.loc[high_idx]
            sell_price_val = sell_row['high']
            sell_price = sell_price_val

            exit_ts = sell_row['timestamp']
            exitFoundon = exit_ts.strftime("%y/%m/%d")

            # Percent gain from global min to global max
            percent_gain = ((sell_price_val - buy_price) / buy_price) * 100 if buy_price != 0 else None

            # Number of candles between min and max (position difference)
            entry_pos = data.index.get_loc(min_idx)
            exit_pos = data.index.get_loc(high_idx)
            dayToProfitSinceEntry = exit_pos - entry_pos

            # How far is the current price from that high (optional)
            current_from_target = ((sell_price_val - last_close) / sell_price_val) * 100 if sell_price_val != 0 else None

        # Append row
        row = {
            'StockName': scrip,
            'buyPrice': buy_price,
            'sellPrice': sell_price,
            'entryFoundon': entryFoundon,
            'exitFoundon': exitFoundon,
            'percentGain': percent_gain,
            'dayToProfitSinceEntry': dayToProfitSinceEntry,
            'current_from_target': current_from_target
        }

        higlowDf.loc[len(higlowDf)] = row



def bollinger_band_strategy(historicalDataDict, scrip):
    data = historicalDataDict[scrip]

    indicator_bb = BollingerBands(close=data["close"], window=200, window_dev=2)
    # Add Bollinger Bands features
    data['bb_bbm'] = indicator_bb.bollinger_mavg()
    data['bb_bbh'] = indicator_bb.bollinger_hband()
    data['bb_bbl'] = indicator_bb.bollinger_lband()

    findings = {}
    for index, candle in data.iterrows():
        if candle['close'] < pd.Series(data['bb_bbl']).loc[index] * 1.03:
            if scrip not in findings:
                findings[scrip] = [[candle, None]]
            elif findings[scrip][-1][-1] is not None:
                findings[scrip].append([candle, None])

        if scrip in findings and candle['high'] >= pd.Series(data['bb_bbh']).loc[index] * 0.97:
            if findings[scrip][-1][-1] is None:
                findings[scrip][-1][-1] = candle

    pd.set_option('display.max_columns', None)
    pd.set_option('display.max_rows', None)
    pd.set_option('display.expand_frame_repr', False)
    for scrip in findings.keys():
        for item in findings[scrip]:
            findingsDataFrame.loc[len(findingsDataFrame)] = [scrip, '', '', '', '', '', '']
            buyCandle = item[0]
            sellCandle = item[1]
            if len(item) == 0:
                continue
            findingsDataFrame.loc[len(findingsDataFrame) - 1]['buyPrice'] = buyCandle['low']
            findingsDataFrame.loc[len(findingsDataFrame) - 1]['entryFoundon'] = datetime.strptime(
                buyCandle['timestamp'], format_string).strftime("%y/%m/%d")
            if sellCandle is not None:
                findingsDataFrame.loc[len(findingsDataFrame) - 1]['percentGain'] = ((sellCandle['high'] - buyCandle[
                    'low']) / buyCandle['low']) * 100
                findingsDataFrame.loc[len(findingsDataFrame) - 1]['dayToProfitSinceEntry'] = (
                        datetime.strptime(sellCandle['timestamp'], format_string) - datetime.strptime(
                    buyCandle['timestamp'], format_string)).days
                findingsDataFrame.loc[len(findingsDataFrame) - 1]['exitFoundon'] = datetime.strptime(
                    sellCandle['timestamp'], format_string).strftime("%y/%m/%d")
                findingsDataFrame.loc[len(findingsDataFrame) - 1]['sellPrice'] = buyCandle['high']
            # print(pd.DataFrame(findingsDataFrame.loc[len(findingsDataFrame)-1]))


envelopeDataFrame = pd.DataFrame(
    columns=['StockName', 'buyPrice', 'sellPrice', 'entryFoundon', 'exitFoundon', 'percentGain',
             'dayToProfitSinceEntry', 'current_from_target'])


def envelope_strategy(historicalDataDict, scrip):
    data = historicalDataDict[scrip]
    indicator_bb = SMAIndicator(close=data["close"], window=200).sma_indicator()
    # Add Bollinger Bands features
    envelope_percent = 13

    findings = {}
    for index, candle in data.iterrows():
        # Buy when price touched lower envelope or center line while downfall
        if ((max(candle['high'], candle['low']) <= pd.Series(indicator_bb).loc[index] * (
                1 - (envelope_percent / 100)) <= min(candle['high'], candle['low'])) or (
                min(candle['high'], candle['low']) < (pd.Series(indicator_bb).loc[index]) < max(candle['high'],
                                                                                                candle['low']))):
            if scrip not in findings:
                findings[scrip] = [[candle, None]]
            else:
                open_position = False
                for entries in findings[scrip]:
                    if entries[1] is None and (envelope_percent - 8) > (
                            (candle['close'] - entries[0]['close']) / entries[0]['close']) * 100 > - (
                            envelope_percent - 8):
                        open_position = True
                if not open_position:
                    findings[scrip].append([candle, None])

        if scrip in findings and candle['low'] >= pd.Series(indicator_bb).loc[index] * (1 + (envelope_percent / 100)):
            for entries in findings[scrip]:
                if entries[1] is None and candle['close'] > (entries[0]['close'] * 1.05):
                    entries[1] = candle

    pd.set_option('display.max_columns', None)
    pd.set_option('display.max_rows', None)
    pd.set_option('display.expand_frame_repr', False)
    for scrip in findings.keys():
        for item in findings[scrip]:
            envelopeDataFrame.loc[len(envelopeDataFrame)] = [scrip, '', '', '', '', '', '', '']
            buyCandle = item[0]
            sellCandle = item[1]
            current_price = pd.DataFrame(historicalDataDict[scrip]).iloc[-1]['close']
            if len(item) == 0:
                continue
            envelopeDataFrame.loc[len(envelopeDataFrame) - 1]['buyPrice'] = buyCandle['low']
            envelopeDataFrame.loc[len(envelopeDataFrame) - 1]['entryFoundon'] = datetime.strptime(
                buyCandle['timestamp'], format_string).strftime("%y/%m/%d")
            if sellCandle is not None:
                envelopeDataFrame.loc[len(envelopeDataFrame) - 1]['percentGain'] = ((sellCandle['high'] - buyCandle[
                    'low']) / buyCandle['low']) * 100
                envelopeDataFrame.loc[len(envelopeDataFrame) - 1]['dayToProfitSinceEntry'] = (
                        datetime.strptime(sellCandle['timestamp'], format_string) - datetime.strptime(
                    buyCandle['timestamp'], format_string)).days
                envelopeDataFrame.loc[len(envelopeDataFrame) - 1]['exitFoundon'] = datetime.strptime(
                    sellCandle['timestamp'], format_string).strftime("%y/%m/%d")
                envelopeDataFrame.loc[len(envelopeDataFrame) - 1]['sellPrice'] = buyCandle['high']
            envelopeDataFrame.loc[len(envelopeDataFrame) - 1]['current_from_target'] = (
                    ((current_price - buyCandle['high']) / buyCandle['high']) * 100)

        # print(pd.DataFrame(findingsDataFrame.loc[len(findingsDataFrame)-1]))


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
    envelope_factor = 0.10
    envelope_high = sma_200 * (1 + envelope_factor)
    envelope_low = sma_200 * (1 - envelope_factor)

    createNewEntry = True
    prevCandle = None
    lastCandleSellSignal = None
    for index, candle in data.iterrows():
        currentCandle = candle
        if (currentCandle['high'] + currentCandle['low']) / 2 <= pd.Series(sma_20).loc[index] < pd.Series(sma_50).loc[
            index] < pd.Series(sma_200).loc[index]:
            if scrip not in smaEntryMap:
                smaEntryMap[scrip] = [[candle, None, False]]
                createNewEntry = False
            elif createNewEntry:
                smaEntryMap[scrip].append([candle, None, False])
                createNewEntry = False
            # if envelope reached than buy at Envelope else at the last candle when price < 20 dma < 50 dma < 100 dma
            if not smaEntryMap[scrip][-1][2]:
                smaEntryMap[scrip][-1][2] = currentCandle['low'] <= envelope_low[index]
                smaEntryMap[scrip][-1][0] = candle
        else:
            createNewEntry = True
        # Sell at the last candle when price > 20 dma > 50 dma > 100 dma
        if scrip in smaEntryMap and (currentCandle['high'] + currentCandle['low']) / 2 >= pd.Series(sma_20).loc[index] > \
                pd.Series(sma_50).loc[index] > pd.Series(sma_200).loc[index]:
            createNewEntry = True
            lastCandleSellSignal = currentCandle
        elif lastCandleSellSignal is not None and scrip in smaEntryMap:
            for sma_entry in smaEntryMap[scrip]:
                if sma_entry[1] is None:
                    sma_entry[1] = lastCandleSellSignal
            lastCandleSellSignal = None

    if scrip in smaEntryMap:
        sma_entry_list = smaEntryMap[scrip]
        foundExit = False
        for sma_entry in sma_entry_list:
            entryPrice = str(sma_entry[0]['low'])
            if sma_entry[1] is not None:
                exitPrice = str(sma_entry[1]['close'])
                exitDate = str(datetime.fromisoformat(sma_entry[1]['timestamp'].split('+')[0]).strftime('%d-%m-%Y'))
                totalDaysPassed = str((datetime.fromisoformat(sma_entry[1]['timestamp']) - datetime.fromisoformat(
                    sma_entry[0]['timestamp'])).days)
                percentIncrease = str(((sma_entry[1]['close'] - sma_entry[0]['low']) / sma_entry[0]['low']) * 100)
                foundExit = True
            else:
                exitPrice = ''
                exitDate = ''
                totalDaysPassed = ''
                percentIncrease = ''
            entryDate = datetime.fromisoformat(sma_entry[0]['timestamp'].split('+')[0]).strftime('%d-%m-%Y')
            foundEntry = True
            envelope = sma_entry[2]

            if scrip not in smaEntryFInalMap:
                smaEntryFInalMap[scrip] = [
                    [scrip, entryPrice, exitPrice, entryDate, exitDate, totalDaysPassed, percentIncrease, foundEntry,
                     foundExit, envelope]]
            else:
                smaEntryFInalMap[scrip].append(
                    [scrip, entryPrice, exitPrice, entryDate, exitDate, totalDaysPassed, percentIncrease, foundEntry,
                     foundExit, envelope])


def colnum_to_excel_letter(n):
    result = ''
    while n >= 0:
        result = chr(n % 26 + ord('A')) + result
        n = n // 26 - 1
    return result


def add_useful_columns(dataframe):
    stockname_col_idx = dataframe.columns.get_loc("StockName")  # 0-based index
    stockname_col_letter = colnum_to_excel_letter(stockname_col_idx)
    dataframe['StockName'] = dataframe['StockName'].str.replace("NSE:", "", regex=False)
    dataframe['StockName'] = dataframe['StockName'].str.replace("-EQ", "", regex=False)
    dataframe["CMP"] = dataframe.index.map(
        lambda i: f'''=IFNA(GOOGLEFINANCE("NSE:" &{stockname_col_letter}{i + 2}, "PRICE"),"")'''
    )

    cmp_col_idx = dataframe.columns.get_loc("CMP")  # 0-based index
    cmp_col_letter = colnum_to_excel_letter(cmp_col_idx)
    dataframe["52W High"] = dataframe.index.map(
        lambda
            i: f'''=IFNA(MAX(ARRAYFORMULA(INDEX(IFNA(GOOGLEFINANCE("NSE:"&{stockname_col_letter}{i + 2}, "high", TODAY()-((365)*4), TODAY()),GOOGLEFINANCE(""&{stockname_col_letter}{i + 2}, "high", TODAY()-((365)*4), TODAY())), , 2))),"")'''
    )
    w52High_col_idx = dataframe.columns.get_loc("52W High")  # 0-based index
    w52High_col_letter = colnum_to_excel_letter(w52High_col_idx)
    dataframe["% from 52W High"] = dataframe.index.map(
        lambda
            i: f'''=IFERROR(((({cmp_col_letter}{i + 2}-{w52High_col_letter}{i + 2})/{w52High_col_letter}{i + 2})*100),"")'''
    )
    buyPrice_col_idx = dataframe.columns.get_loc("buyPrice")  # 0-based index
    buyPrice_col_letter = colnum_to_excel_letter(buyPrice_col_idx)
    dataframe["% from Entry"] = dataframe.index.map(
        lambda
            i: f'''=IFERROR(ROUND(((({cmp_col_letter}{i + 2}-{buyPrice_col_letter}{i + 2})/{buyPrice_col_letter}{i + 2})*100),2),100)'''
    )
    dataframe["CMP below 200 day DMA"] = dataframe.index.map(
        lambda
            i: f'''=(({cmp_col_letter}{i + 2} - AVERAGE(QUERY(GOOGLEFINANCE("NSE:"&{stockname_col_letter}{i + 2}, "close", TODAY()-300, TODAY()), "select Col2 order by Col1 desc limit 200", 0)))/{cmp_col_letter}{i + 2})*100'''
    )
    return dataframe


def write_to_google_sheets(sheetName, dataframeToWrite):
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]

    # Load credentials from your JSON key
    creds = ServiceAccountCredentials.from_json_keyfile_name("gspread-creds.json", scope)

    # Connect to the Google Sheet using the credentials
    spread = Spread("TradeLogBook", creds=creds)

    spread.df_to_sheet(dataframeToWrite, index=False, sheet=sheetName, start='A1', replace=True)


# Function to find volume spikes
def find_volume_spikes(df, volume_column='volume', threshold=2.0):
    # Calculate the rate of change
    df['rate_of_change'] = np.diff(df[volume_column], prepend=np.nan) / df[volume_column].shift(1)

    # Identify spikes based on the threshold
    df['spike'] = df['rate_of_change'] > threshold

    return df


def find_volume_spikes2(df, volume_column='volume', window=20, threshold=2):
    # Calculate the rolling mean and standard deviation
    df['rolling_mean'] = df[volume_column].rolling(window=window).mean()
    df['rolling_std'] = df[volume_column].rolling(window=window).std()

    # Identify spikes based on the threshold
    df['spike'] = (df[volume_column] > (df['rolling_mean'] + threshold * df['rolling_std']))

    return df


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

with open('/Users/tewani/Downloads/Trading - Hemant Jain/New_Super_Stocks.txt', 'r') as file:
    file_content = file.read()

    # Step 2: Split the content based on the comma
    new_super_stocks = file_content.split(',')
    new_super_stocks = [stock.strip() + '-EQ' for stock in new_super_stocks]

with open('/Users/tewani/Downloads/Trading - Hemant Jain/New_Good_Stocks.txt', 'r') as file:
    file_content = file.read()

    # Step 2: Split the content based on the comma
    new_good_stocks = file_content.split(',')
    new_good_stocks = [stock.strip() + '-EQ' for stock in new_good_stocks]

with open('/Users/tewani/Downloads/Trading - Hemant Jain/SuperStrategyStocks17Feb.txt', 'r') as file:
    file_content = file.read()

    # Step 2: Split the content based on the comma
    new_200_stocks = file_content.split(',')
    new_200_stocks = [stock.strip() + '-EQ' if 'NSE' in stock else stock.strip() for stock in new_200_stocks]
# Step 3: Trim any leading or trailing whitespace from each word and Step 4: Append `-EQ` to each word
smaEntryFInalMap = {}
formatted_date_time_fileName = datetime.now().strftime("%d%m%H%M")


def get_200_stocks():
    global scope, creds, spread, df, df
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_name("gspread-creds.json", scope)
    # Step 2: Connect to your Google Sheet
    spread = Spread("TradeLogBook", creds=creds)
    # Step 3: Read the sheet as DataFrame
    # Replace 'sheetName' with the name of the sheet tab you want to read
    df = spread.sheet_to_df(sheet='Sheet3')
    # Step 3: Clean column names (remove spaces, special characters)
    df.columns = df.columns.str.strip()
    df["ROCE %"] = pd.to_numeric(df["ROCE %"], errors='coerce')
    df["Debt / Eq"] = pd.to_numeric(df["Debt / Eq"], errors='coerce')
    df["Mar Cap Rs.Cr."] = pd.to_numeric(df["Mar Cap Rs.Cr."], errors='coerce')
    df["ROE %"] = pd.to_numeric(df["ROE %"], errors='coerce')
    df["Net Profit Last Year"] = pd.to_numeric(df["Net Profit Last Year"], errors='coerce')
    df['scrip'] = 'NSE:' + df['scrip'] + '-EQ'
    banking_sectors = ["Banks", "Finance", "Financial Services"]
    condition_banking = (
            df["Sector"].str.contains("|".join(banking_sectors), case=False, na=False) &
            (df["ROE %"] >= 9) &
            (df["Mar Cap Rs.Cr."] > 200) &
            (df["Net Profit Last Year"] >= 200)
    )
    condition_non_banking = (
            (~df["Sector"].str.contains("|".join(banking_sectors), case=False, na=False)) &
            (df["ROCE %"] >= 11) &
            (df["Debt / Eq"] <= 0.3) &
            (df["Mar Cap Rs.Cr."] >= 200) &
            (df["Net Profit Last Year"] >= 200)
    )

    # Step 5: Apply the filter
    final_df = df[condition_banking | condition_non_banking]
    len(final_df)
    # Step 6: Get list of "Stock Symbol"
    scrip_list = final_df["scrip"].tolist()

    return scrip_list

def get_nifty_100():

    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_name("gspread-creds.json", scope)
    # Step 2: Connect to your Google Sheet
    spread = Spread("TradeLogBook", creds=creds)
    # Step 3: Read the sheet as DataFrame
    # Replace 'sheetName' with the name of the sheet tab you want to read
    df_nifty_100 = spread.sheet_to_df(sheet='Sheet3')
    # Step 3: Clean column names (remove spaces, special characters)
    df_nifty_100.columns = df_nifty_100.columns.str.strip()
    df_nifty_100["ROCE %"] = pd.to_numeric(df_nifty_100["ROCE %"], errors='coerce')
    df_nifty_100["Debt / Eq"] = pd.to_numeric(df_nifty_100["Debt / Eq"], errors='coerce')
    df_nifty_100["Mar Cap Rs.Cr."] = pd.to_numeric(df_nifty_100["Mar Cap Rs.Cr."], errors='coerce')
    df_nifty_100["ROE %"] = pd.to_numeric(df_nifty_100["ROE %"], errors='coerce')
    df_nifty_100["Net Profit Last Year"] = pd.to_numeric(df_nifty_100["Net Profit Last Year"], errors='coerce')
    df_nifty_100['scrip'] = 'NSE:' + df_nifty_100['scrip'] + '-EQ'

    df_nifty_100 = df_nifty_100.sort_values(by=['Mar Cap Rs.Cr.'] , ascending=False).reset_index(drop=True)

    df_nifty_100['mcap_rank'] = df_nifty_100['Mar Cap Rs.Cr.'].rank(
        method='dense', ascending=False
    ).astype(int)    # Step 6: Get list of "Stock Symbol"
    df_nifty_100 = df_nifty_100[df_nifty_100['mcap_rank'] <= 100]
    scrip_list = df_nifty_100["scrip"].tolist()

    return scrip_list

def get_good_45():

    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_name("gspread-creds.json", scope)
    # Step 2: Connect to your Google Sheet
    spread = Spread("TradeLogBook", creds=creds)
    # Step 3: Read the sheet as DataFrame
    # Replace 'sheetName' with the name of the sheet tab you want to read
    df_good_45 = spread.sheet_to_df(sheet='Sheet3')
    # Step 3: Clean column names (remove spaces, special characters)
    df_good_45.columns = df_good_45.columns.str.strip()
    df_good_45["ROCE %"] = pd.to_numeric(df_good_45["ROCE %"], errors='coerce')
    df_good_45["Debt / Eq"] = pd.to_numeric(df_good_45["Debt / Eq"], errors='coerce')
    df_good_45["Mar Cap Rs.Cr."] = pd.to_numeric(df_good_45["Mar Cap Rs.Cr."], errors='coerce')
    df_good_45["ROE %"] = pd.to_numeric(df_good_45["ROE %"], errors='coerce')
    df_good_45["Net Profit Last Year"] = pd.to_numeric(df_good_45["Net Profit Last Year"], errors='coerce')
    df_good_45['scrip'] = 'NSE:' + df_good_45['scrip'] + '-EQ'

    df_good_45 = df_good_45.sort_values(by=['Mar Cap Rs.Cr.'] , ascending=False)
    df_good_45['mcap_rank'] = df_good_45['Mar Cap Rs.Cr.'].rank(
        method='dense', ascending=False
    ).astype(int)

    # 1️⃣ Create industry-wise rank based on Market Cap
    df_good_45['industry_rank'] = (
        df_good_45
        .groupby(['Sector', 'Industry'])['Mar Cap Rs.Cr.']
        .rank(method='dense', ascending=False)
        .astype(int)
    )

    # 2️⃣ Filter: outside top 100 overall, but top 3 in their industry
    df_industry_picks = df_good_45[
        (df_good_45['mcap_rank'] > 100) &
        (df_good_45['industry_rank'] < 4)
        ]


    # Step 6: Get list of "Stock Symbol"
    scrip_list = df_industry_picks["scrip"].tolist()

    return scrip_list


new_200_stocks_1 = get_200_stocks()
nifty_100 = get_nifty_100()
new_super_stocks_1 = get_nifty_100()
new_good_stocks_1 = get_good_45()



# logic Start
if True:
    stocks1 = []
    stocks1.extend(stocksSuper45)
    stocks1.extend(stocksGood45)
    stocks1.extend(new_super_stocks_1)
    stocks1.extend(new_good_stocks_1)
    for scrip in set(stocks1):
        if scrip not in historicalDataDict:
            historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 800)
        high_low_52wk_strategy(historicalDataDict, scrip)

    higlowDf = add_useful_columns(higlowDf)

    # Load credentials from your JSON key
    write_to_google_sheets('52WkHighLow-' + formatted_date_time_fileName, higlowDf)

    # findingsDataFrame.to_csv('/Users/tewani/Downloads/tradingResults/Bollinger-'+formatted_date_time_fileName + '.csv')



if True:
    stocks1 = []
    stocks1.extend(stocksSuper45)
    stocks1.extend(stocksGood45)
    stocks1.extend(new_super_stocks_1)
    stocks1.extend(new_good_stocks_1)
    for scrip in set(stocks1):
        if scrip not in historicalDataDict:
            historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 800)
        bollinger_band_strategy(historicalDataDict, scrip)

    findingsDataFrame = add_useful_columns(findingsDataFrame)

    # Load credentials from your JSON key
    write_to_google_sheets('BollingerBand-' + formatted_date_time_fileName, findingsDataFrame)

    # findingsDataFrame.to_csv('/Users/tewani/Downloads/tradingResults/Bollinger-'+formatted_date_time_fileName + '.csv')

if True:
    stocks1 = ['NSE:AAVAS-EQ', 'NSE:ABB-EQ', 'NSE:ABBOTINDIA-EQ']
    stocks1.extend(stocksSuper45)
    stocks1.extend(new_super_stocks_1)
    for scrip in stocks1:
        if scrip not in historicalDataDict:
            historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 800)
        envelope_strategy(historicalDataDict, scrip)
    findingsDataFrame = add_useful_columns(envelopeDataFrame)

    # Load credentials from your JSON key
    write_to_google_sheets('Envelope-' + formatted_date_time_fileName, envelopeDataFrame)
    # envelopeDataFrame.to_csv('/Users/tewani/Downloads/tradingResults/Envelope-'+formatted_date_time_fileName + '.csv')

if True:
    stocks2 = []
    stocks2.extend(new_super_stocks_1)
    stocks2.extend(stocksSuper45)
    for scrip in set(stocks2):
        if scrip not in historicalDataDict:
            historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 800)
        smaEntriesNew(historicalDataDict, scrip)
        # findStocksWith20PerRally(historicalDataDict, scrip)
        time.sleep(2)

    print("---------------- SMA ENTRY NEW ----------------------")

    columns = [
        'StockName',
        'buyPrice',
        'ExitPrice',
        'EntryDate',
        'ExitDate',
        'TotalDays',
        'PercentIncrease',
        'FoundEntry',
        'FoundExit',
        'Envelope'
    ]

    # Step 1: Flatten and clean the data
    cleaned_rows = []

    for key, value_lists in smaEntryFInalMap.items():
        for row in value_lists:
            cleaned_row = []
            for i, val in enumerate(row):
                if isinstance(val, str):
                    val = val.replace("'", "").strip()
                    if i in [1, 2, 6]:  # EntryPrice, ExitPrice, PercentIncrease
                        try:
                            val = float(val) if val else None
                        except ValueError:
                            val = None
                    elif i in [5]:  # TotalDays
                        try:
                            val = int(val) if val else None
                        except ValueError:
                            val = None
                    elif i in [3, 4]:  # EntryDate, ExitDate
                        try:
                            val = pd.to_datetime(val, format="%d-%m-%Y") if val else None
                        except Exception:
                            val = None
                cleaned_row.append(val)
            cleaned_rows.append(cleaned_row)

    # Step 2: Create DataFrame
    smaDf = pd.DataFrame(cleaned_rows, columns=columns)
    add_useful_columns(smaDf)
    write_to_google_sheets("SMA-" + formatted_date_time_fileName, smaDf)

    set1 = set()
    for scrip in smaEntryFInalMap:
        for item in smaEntryFInalMap[scrip]:
            if str(item) not in set1:
                set1.add(str(item))
                print(scrip, item)

"""def add_to_dynamic_buckets(buckets_dict, value, percent=2):
    for bucket_key in buckets_dict:
        start, end = map(float, bucket_key.split('-'))
        if start <= value <= end:
            buckets_dict[bucket_key] += 1
            return  # Done — already in existing bucket

    # If no existing bucket matched → create new one
    range_margin = value * (percent / 100)
    new_start = round(value - range_margin, 2)
    new_end = round(value + range_margin, 2)
    new_key = f"{new_start}-{new_end}"
    buckets_dict[new_key] = 1
"""


def sNrFilteredSwing_old():
    # Step 1: Get all candles
    AllCandles = helper_angel.getHistorical_old("NSE:SBICARD-EQ", 7200, 1500)
    df = AllCandles.reset_index(drop=True)

    # Step 2: Initialize filtered candle list and type tracking
    FilteredCandles = []
    last_candle_type = None  # "HighCandle" or "LowCandle"

    for i in range(1, len(df) - 1):
        prev = df.iloc[i - 1]
        curr = df.iloc[i]
        next_ = df.iloc[i + 1]
        store = False

        # Check for HighCandle
        if curr["high"] > prev["high"] and curr["high"] > next_["high"]:
            if not FilteredCandles:
                FilteredCandles.append(curr)
                last_candle_type = "HighCandle"
            elif last_candle_type == "LowCandle":
                last_high = FilteredCandles[-1]["high"]
                if abs(curr["high"] - last_high) >= 0.10 * last_high:
                    FilteredCandles.append(curr)
                    last_candle_type = "HighCandle"
            elif last_candle_type == "HighCandle":
                # Replace previous HighCandle if new one is higher
                if curr["high"] > FilteredCandles[-1]["high"]:
                    FilteredCandles[-1] = curr  # Replace with newer high
                    last_candle_type = "HighCandle"

        # Check for LowCandle
        elif curr["low"] < prev["low"] and curr["low"] < next_["low"]:
            if not FilteredCandles:
                FilteredCandles.append(curr)
                last_candle_type = "LowCandle"
            elif last_candle_type == "HighCandle":
                last_low = FilteredCandles[-1]["low"]
                if abs(curr["low"] - last_low) >= 0.10 * last_low:
                    FilteredCandles.append(curr)
                    last_candle_type = "LowCandle"
            elif last_candle_type == "LowCandle":
                # Replace previous LowCandle if new one is lower
                if curr["low"] < FilteredCandles[-1]["low"]:
                    FilteredCandles[-1] = curr
                    last_candle_type = "LowCandle"

    # Step 3: Convert FilteredCandles to DataFrame
    Filtered_df = pd.DataFrame(FilteredCandles)

    # Step 4: Apply sNr() on Filtered_df
    max_price = 4500
    bucket_size = int(max_price * 0.05)
    low_bucket_counts = defaultdict(int)
    high_bucket_counts = defaultdict(int)

    for low in Filtered_df['low']:
        if pd.isna(low):
            continue
        bucket_number = math.floor(low / bucket_size)
        bucket_key = f"{bucket_number * bucket_size}-{(bucket_number + 1) * bucket_size - 1}"
        low_bucket_counts[bucket_key] += 1

    for high in Filtered_df['high']:
        if pd.isna(high):
            continue
        bucket_number = math.floor(high / bucket_size)
        bucket_key = f"{bucket_number * bucket_size}-{(bucket_number + 1) * bucket_size - 1}"
        high_bucket_counts[bucket_key] += 1

    # Step 5: Print results
    print("\n=== Low Buckets (Filtered Candles) ===")
    for bucket, count in sorted(low_bucket_counts.items(), key=lambda x: int(x[0].split('-')[0])):
        print(f"Bucket {bucket}: {count} times")

    print("\n=== High Buckets (Filtered Candles) ===")
    for bucket, count in sorted(high_bucket_counts.items(), key=lambda x: int(x[0].split('-')[0])):
        print(f"Bucket {bucket}: {count} times")

    find_levels(low_bucket_counts, high_bucket_counts)


def add_to_dynamic_buckets(buckets_dict, candle_type, low ,high, percent=2):
    matching_buckets = []

    for bucket_key in buckets_dict:
        start, end = map(float, bucket_key.split('-'))

        # Check for overlap: any part of candle overlaps bucket
        if start <= low <= end or start <= high <= end or low <= start <= high or low <= end <= high:
            matching_buckets.append((start, end, bucket_key))
            print(start, end, low, high)


    if matching_buckets:
        # Sort and pick based on candle_type
        if candle_type == "LowCandle":
            chosen_bucket = min(matching_buckets, key=lambda x: x[0])  # lowest start
        else:  # HighCandle
            chosen_bucket = max(matching_buckets, key=lambda x: x[1])  # highest end

        buckets_dict[chosen_bucket[2]] += 1
        return

    # No overlap → create new bucket
    if candle_type == "LowCandle":
        range_margin = low * (percent / 100)
        new_start = round(low - range_margin, 2)
        new_end = round(low + range_margin, 2)
    else:  # HighCandle
        range_margin = high * (percent / 100)
        new_start = round(high - range_margin, 2)
        new_end = round(high + range_margin, 2)

    new_key = f"{new_start}-{new_end}"
    buckets_dict[new_key] = 1

def sNrFilteredSwing(scrip, duration):
    # Step 1: Get all candles
    AllCandles = helper_angel.getHistorical_old(scrip, 1440, duration)
    if AllCandles is None or AllCandles.empty:
        return pd.DataFrame()
    df = AllCandles.reset_index(drop=True)

    ## newly added to convert data into monthly
    AllCandles['timestamp'] = pd.to_datetime(AllCandles['timestamp'])
    AllCandles['idx'] = pd.to_datetime(AllCandles['timestamp']).dt.day
    AllCandles['timestamp'] = AllCandles['timestamp'].dt.to_period('M').astype(str)

    AllCandles['high'] = AllCandles.groupby('timestamp')['high'].transform('max')
    AllCandles['low'] = AllCandles.groupby('timestamp')['low'].transform('min')
    AllCandles['open'] = AllCandles.loc[AllCandles.groupby('timestamp')['idx'].idxmin(), ['open']]
    AllCandles['close'] = AllCandles.loc[AllCandles.groupby('timestamp')['idx'].idxmax() , ['close'] ]
    AllCandles = AllCandles.groupby('timestamp')[['timestamp','open','high','low','close']].min()

    df = AllCandles.reset_index(drop=True)
    ## newly added to convert data into monthly
    # Step 2: Initialize filtered candle list and type tracking
    FilteredCandles = []
    last_candle_type = None  # "HighCandle" or "LowCandle"

    result = pd.DataFrame(columns = ['stockname', 'high', 'low', 'open', 'close', 'type', 'candles','count'])
    prev = None

    for i in range(1, len(df) - 1):
        curr = df.iloc[i]
        curr_close = max(curr['open'], curr['close'])
        curr_open = min(curr['open'], curr['close'])
        

        if scrip in result['stockname'].values:
            prev_bet_curr_highs = (result['stockname'] == scrip) & (result['type'] == 'Resistance') & ( curr_close <= result['high']) & (result['high'] <= curr['high'])
            curr_bet_prev_highs = (result['stockname'] == scrip) & (result['type'] == 'Resistance')  & ( result['cal_close'] <= curr['high']) & (curr['high'] <= result['high'])
            processedHigh = False
            if not processedHigh and len(result[curr_bet_prev_highs])!=0 :
                for idx,row in result[curr_bet_prev_highs].iterrows():
                    if ( (abs(result.at[idx,'high'] - curr['high']) / ((result.at[idx,'high'] + curr['high']) / 2) * 100) < 4):
                        result.at[idx,'candles'].append(curr)
                        result.at[idx,'count'] = len(result.at[idx,'candles'])
                        result.at[idx,'cal_close'] = min(result.at[idx,'cal_close'],curr_close)
                        result.at[idx,'high'] = max(result.at[idx,'high'],curr['high'])
                        processedHigh = True
            if not processedHigh and len(result[ prev_bet_curr_highs])!=0  :
                for idx,row in result[prev_bet_curr_highs].iterrows():
                    if  ( (abs(result.at[idx,'high'] - curr['high']) / ((result.at[idx,'high'] + curr['high']) / 2) * 100) < 4):
                        result.at[idx,'candles'].append(curr)
                        result.at[idx,'count'] = len(result.at[idx,'candles'])
                        result.at[idx,'cal_close'] = min(result.at[idx,'cal_close'],curr_close)
                        result.at[idx,'high'] = max(result.at[idx,'high'],curr['high'])
                        processedHigh = True
            if not processedHigh:
                result = pd.concat([pd.DataFrame({
                    'stockname': [scrip],
                    'high': [curr['high']],
                    'low': [curr['low']],
                    'open': [curr['open']],
                    'close': [curr['close']],
                    'type': ["Resistance"],
                    'candles': [list((curr,))],
                    'count': [1],
                    'cal_open': [min(curr['open'], curr['close'])],
                    'cal_close': [max(curr['open'], curr['close'])]
                }),result])
                result.reset_index(drop=True, inplace=True)

            prev_bet_curr_lows = (result['stockname'] == scrip) & (result['type'] == 'Support')  & ( curr_open >= result['low']) & (result['low'] >= curr['low'])
            curr_bet_prev_lows = (result['stockname'] == scrip) & (result['type'] == 'Support')  & (result['cal_open'] >= curr['low']) & (curr['low'] >= result['low'])
            processedLow = False
            if not processedLow and len(result[ curr_bet_prev_lows])!=0  :
                for idx,row in result[curr_bet_prev_lows].iterrows():
                    if  ( (abs(result.at[idx,'low'] - curr['low']) / ((result.at[idx,'low'] + curr['low']) / 2) * 100) < 4):
                        result.at[idx,'candles'].append(curr)
                        result.at[idx,'count'] = len(result.at[idx,'candles'])
                        result.at[idx,'cal_open'] = max(result.at[idx,'cal_open'],curr_open)
                        result.at[idx,'low'] = min(result.at[idx,'low'],curr['low'])
                        processedLow = True
            if not processedLow and  len(result[prev_bet_curr_lows])!=0  :
                for idx,row in result[prev_bet_curr_lows].iterrows():
                    if  ( (abs(result.at[idx,'low'] - curr['low']) / ((result.at[idx,'low'] + curr['low']) / 2) * 100) < 4)              :
                        result.at[idx,'candles'].append(curr)
                        result.at[idx,'count'] = len(result.at[idx,'candles'])
                        result.at[idx,'cal_open'] = max(result.at[idx,'cal_open'],curr_open)
                        result.at[idx,'low'] = min(result.at[idx,'low'],curr['low'])
                        processedLow = True
            if not processedLow:
                result = pd.concat([pd.DataFrame({
                    'stockname': [scrip],
                    'high': [curr['high']],
                    'low': [curr['low']],
                    'open': [curr['open']],
                    'close': [curr['close']],
                    'type': ["Support"],
                    'candles': [list((curr,))],
                    'count': [1],
                    'cal_open': [min(curr['open'], curr['close'])],
                    'cal_close': [max(curr['open'], curr['close'])]
                }),result])
                result.reset_index(drop=True, inplace=True)
        else:
            result = pd.concat([pd.DataFrame({
                'stockname': [scrip],
                'high': [curr['high']],
                'low': [curr['low']],
                'open': [curr['open']],
                'close': [curr['close']],
                'type': ["Resistance"],
                'candles': [list((curr,))],
                'count': [1],
                'cal_open': [min(curr['open'], curr['close'])],
                'cal_close': [max(curr['open'], curr['close'])]
            }),result])

            result = pd.concat([pd.DataFrame({
                'stockname': [scrip],
                'high': [curr['high']],
                'low': [curr['low']],
                'open': [curr['open']],
                'close': [curr['close']],
                'type': ["Support"],
                'candles': [list((curr,))],
                'count': [1],
                'cal_open': [min(curr['open'], curr['close'])],
                'cal_close': [max(curr['open'], curr['close'])]
            }),result])
            result.reset_index(drop=True, inplace=True)
    return result
    print()
TOL = 0.02  # 2%


def remove_close_resistances_for_same_support(df, tol=TOL):
    """
    For the same Support:
    if Resistances are within tol (2%), keep the lower Resistance.
    """
    df = df.copy()
    to_drop = set()

    # group by exact Support value
    for support, grp in df.groupby('Support'):
        # sort by Resistance ascending → lowest first (we keep this)
        grp_sorted = grp.sort_values('Resistance', ascending=True)

        keep_res = None
        for idx, row in grp_sorted.iterrows():
            if keep_res is None:
                keep_res = row['Resistance']
                continue

            diff_pct = (row['Resistance'] - keep_res) / keep_res
            if diff_pct <= tol:
                # this Resistance is within 2% of a lower one → drop this (higher) row
                to_drop.add(idx)
            else:
                # now this becomes the new base Resistance to compare against
                keep_res = row['Resistance']

    return df.drop(index=list(to_drop))


def remove_close_supports_for_same_resistance(df, tol=TOL):
    """
    For the same Resistance:
    if Supports are within tol (2%), keep the higher Support.
    """
    df = df.copy()
    to_drop = set()

    # group by exact Resistance value
    for res, grp in df.groupby('Resistance'):
        # sort by Support descending → highest first (we keep this)
        grp_sorted = grp.sort_values('Support', ascending=False)

        keep_sup = None
        for idx, row in grp_sorted.iterrows():
            if keep_sup is None:
                keep_sup = row['Support']
                continue

            diff_pct = (keep_sup - row['Support']) / keep_sup
            if diff_pct <= tol:
                # this Support is within 2% of a higher one → drop this (lower) row
                to_drop.add(idx)
            else:
                keep_sup = row['Support']

    return df.drop(index=list(to_drop))
def sNrFilteredSwingD_18Nov(scrip, duration, gain):
    # Step 1: Get all candles
    AllCandles = helper_angel.getHistorical_old(scrip, 1440, 250)
    df = AllCandles.reset_index(drop=True)

    ## newly added to convert data into monthly
    ## df = AllCandles.reset_index(drop=True)
    ## newly added to convert data into monthly
    # Step 2: Initialize filtered candle list and type tracking
    FilteredCandles = []
    last_candle_type = None  # "HighCandle" or "LowCandle"

    for i in range(1, len(df) - 1):
        prev = df.iloc[i - 1]
        curr = df.iloc[i]
        next_ = df.iloc[i + 1]

        # Check for HighCandle
        if curr["high"] > prev["high"] and curr["high"] > next_["high"]:
            if not FilteredCandles:
                row = curr.copy()
                row["candle_type"] = "HighCandle"
                FilteredCandles.append(row)
                last_candle_type = "HighCandle"
            elif last_candle_type == "LowCandle":
                last_low = FilteredCandles[-1]["low"]
                if abs(curr["high"] - last_low) >= gain * last_low:
                    row = curr.copy()
                    row["candle_type"] = "HighCandle"
                    FilteredCandles.append(row)
                    last_candle_type = "HighCandle"
            elif last_candle_type == "HighCandle":
                if curr["high"] > FilteredCandles[-1]["high"]:
                    row = curr.copy()
                    row["candle_type"] = "HighCandle"
                    FilteredCandles[-1] = row
                    last_candle_type = "HighCandle"

        # Check for LowCandle
        elif curr["low"] < prev["low"] and curr["low"] < next_["low"]:
            if not FilteredCandles:
                row = curr.copy()
                row["candle_type"] = "LowCandle"
                FilteredCandles.append(row)
                last_candle_type = "LowCandle"
            elif last_candle_type == "HighCandle":
                last_high = FilteredCandles[-1]["high"]
                if abs(curr["low"] - last_high) >= (gain/(1+gain)) * last_high:
                    row = curr.copy()
                    row["candle_type"] = "LowCandle"
                    FilteredCandles.append(row)
                    last_candle_type = "LowCandle"
            elif last_candle_type == "LowCandle":
                if curr["low"] < FilteredCandles[-1]["low"]:
                    row = curr.copy()
                    row["candle_type"] = "LowCandle"
                    FilteredCandles[-1] = row
                    last_candle_type = "LowCandle"

    # Step 3: Convert FilteredCandles to DataFrame
    df = pd.DataFrame(FilteredCandles)

    # df = your candles DataFrame
    # scrip = your stock name string

    # -----------------------------------------
    # 1. Separate & Rank
    # -----------------------------------------

    df_low = (
        df[df['candle_type'] == 'LowCandle']
        .sort_values('low', ascending=False)
        .reset_index(drop=True)
    )
    df_low['low_rank'] = range(1, len(df_low) + 1)

    df_high = (
        df[df['candle_type'] == 'HighCandle']
        .sort_values('high', ascending=False)
        .reset_index(drop=True)
    )
    df_high['high_rank'] = range(1, len(df_high) + 1)

    # -----------------------------------------
    # 2. Cross join low × high → ALL combinations
    # -----------------------------------------

    df_low2  = df_low.assign(key=1)
    df_high2 = df_high.assign(key=1)

    pairs = (
        df_low2.merge(df_high2, on='key', suffixes=('_low', '_high'))
        .drop(columns='key')
    )

    # -----------------------------------------
    # 3. Keep only pairs where high ≥ low × 1.10
    # -----------------------------------------


    # -----------------------------------------
    # 4. Build result DF
    # -----------------------------------------

    valid_pairs = pairs[pairs['high_high'] >= pairs['low_low'] * (1+gain)]

    # 4. Build result DF
    if not valid_pairs.empty:

        valid_pairs['StockName'] = scrip
        valid_pairs['count'] = valid_pairs['low_rank'] + valid_pairs['high_rank']

        result = valid_pairs[['StockName',
                              'count',
                              'high_high',     # Resistance
                              'low_low']]      # Support

        result = result.rename(columns={'high_high': 'Resistance',
                                        'low_low': 'Support'})
    else:
        result = pd.DataFrame(columns=['StockName', 'count', 'Resistance', 'Support'])

    scored = result.copy()


    if not result.empty:
        scored = result.copy()

        high_touches = []
        low_touches  = []

        for _, ch in scored.iterrows():
            res = ch['Resistance']
            sup = ch['Support']

            # +1 for every candle whose HIGH touches/crosses channel high
            ht = (df['high'] >= res).sum()

            # +1 for every candle whose LOW goes below/equal channel low
            lt = (df['low'] <= sup).sum()

            high_touches.append(ht)
            low_touches.append(lt)

        scored['high_touches'] = high_touches
        scored['low_touches']  = low_touches

        # total score: +1 per high-touch and +1 per low-break
        scored['score'] = scored['high_touches'] + scored['low_touches']

    else:
        scored = result  # empty

    ##print(scored)
    # ---- apply both rules ----

    ###result_clean = remove_close_resistances_for_same_support(result, tol=0.02)
    ##result_clean = remove_close_supports_for_same_resistance(result_clean, tol=0.02)
    if scored.empty:
        best_by_support = pd.DataFrame(columns=scored.columns)
    else:
        best_by_support = (
            scored.loc[
                scored.groupby('Support')['score'].idxmax()
            ]
            .reset_index(drop=True)
        )
    return best_by_support

def sNrFilteredSwingD(scrip):
    # Step 1: Get all candles
    AllCandles = helper_angel.getHistorical_old(scrip, 1440, 960)
    df = AllCandles.reset_index(drop=True)

    ## newly added to convert data into monthly
    AllCandles['timestamp'] = pd.to_datetime(AllCandles['timestamp'])
    AllCandles['idx'] = pd.to_datetime(AllCandles['timestamp']).dt.day
    AllCandles['timestamp'] = AllCandles['timestamp'].dt.to_period('M').astype(str)

    AllCandles['high'] = AllCandles.groupby('timestamp')['high'].transform('max')
    AllCandles['low'] = AllCandles.groupby('timestamp')['low'].transform('min')
    AllCandles['open'] = AllCandles.loc[AllCandles.groupby('timestamp')['idx'].idxmin(), ['open']]
    AllCandles['close'] = AllCandles.loc[AllCandles.groupby('timestamp')['idx'].idxmax() , ['close'] ]
    AllCandles = AllCandles.groupby('timestamp')[['timestamp','open','high','low','close']].min()

    ## df = AllCandles.reset_index(drop=True)
    ## newly added to convert data into monthly
    # Step 2: Initialize filtered candle list and type tracking
    FilteredCandles = []
    last_candle_type = None  # "HighCandle" or "LowCandle"

    for i in range(1, len(df) - 1):
        prev = df.iloc[i - 1]
        curr = df.iloc[i]
        next_ = df.iloc[i + 1]

        # Check for HighCandle
        if curr["high"] > prev["high"] and curr["high"] > next_["high"]:
            if not FilteredCandles:
                row = curr.copy()
                row["candle_type"] = "HighCandle"
                FilteredCandles.append(row)
                last_candle_type = "HighCandle"
            elif last_candle_type == "LowCandle":
                last_high = FilteredCandles[-1]["high"]
                if abs(curr["high"] - last_high) >= 0.10 * last_high:
                    row = curr.copy()
                    row["candle_type"] = "HighCandle"
                    FilteredCandles.append(row)
                    last_candle_type = "HighCandle"
            elif last_candle_type == "HighCandle":
                if curr["high"] > FilteredCandles[-1]["high"]:
                    row = curr.copy()
                    row["candle_type"] = "HighCandle"
                    FilteredCandles[-1] = row
                    last_candle_type = "HighCandle"

        # Check for LowCandle
        elif curr["low"] < prev["low"] and curr["low"] < next_["low"]:
            if not FilteredCandles:
                row = curr.copy()
                row["candle_type"] = "LowCandle"
                FilteredCandles.append(row)
                last_candle_type = "LowCandle"
            elif last_candle_type == "HighCandle":
                last_low = FilteredCandles[-1]["low"]
                if abs(curr["low"] - last_low) >= 0.10 * last_low:
                    row = curr.copy()
                    row["candle_type"] = "LowCandle"
                    FilteredCandles.append(row)
                    last_candle_type = "LowCandle"
            elif last_candle_type == "LowCandle":
                if curr["low"] < FilteredCandles[-1]["low"]:
                    row = curr.copy()
                    row["candle_type"] = "LowCandle"
                    FilteredCandles[-1] = row
                    last_candle_type = "LowCandle"

    # Step 3: Convert FilteredCandles to DataFrame
    Filtered_df = pd.DataFrame(FilteredCandles)

    # Step 4: Build dynamic buckets
    low_bucket_counts = {}
    high_bucket_counts = {}

    for _, row in Filtered_df.iterrows():
        if row.get("candle_type") == "LowCandle" and pd.notna(row["low"]):
            add_to_dynamic_buckets(low_bucket_counts, row["candle_type"], row["low"], row["high"], percent=3)
        elif row.get("candle_type") == "HighCandle" and pd.notna(row["high"]):
            add_to_dynamic_buckets(high_bucket_counts, row["candle_type"], row["low"], row["high"], percent=3)

    # Step 5: Print results
    print("\n=== Low Buckets (Dynamic) ===")
    for bucket, count in sorted(low_bucket_counts.items(), key=lambda x: float(x[0].split('-')[0])):
        print(f"Bucket {bucket}: {count} times")

    print("\n=== High Buckets (Dynamic) ===")
    for bucket, count in sorted(high_bucket_counts.items(), key=lambda x: float(x[0].split('-')[0])):
        print(f"Bucket {bucket}: {count} times")

    return find_support_resistance(low_bucket_counts, high_bucket_counts)



def get_bucket_width(bucket_key):
    start, end = map(float, bucket_key.split('-'))
    return end - start


def find_support_resistance(low_bucket_counts, high_bucket_counts):
    val1_range, val2_range = -1, -1
    val1_count, val2_count = -1, -1

    # --- Step 1: Find support zone ---
    valid_lows = [(k, v) for k, v in low_bucket_counts.items() if v >= 2]
    if not valid_lows:
        return -1, -1, -1, -1

    max_count = max(v for k, v in valid_lows)
    tied_lows = [(k, v) for k, v in valid_lows if v == max_count]

    if len(tied_lows) == 1:
        val1_range, val1_count = tied_lows[0]
    else:
        # Sort tied buckets by start value
        starts = [(float(k.split('-')[0]), k) for k, _ in tied_lows]
        starts.sort()
        bucket_width = get_bucket_width(starts[0][1])
        spread = starts[-1][0] - starts[0][0]

        # Apply tie-break rule
        if spread <= 2 * bucket_width:
            chosen = starts[-1][1]  # pick higher range
        else:
            chosen = starts[0][1]  # pick lower range

        val1_range = chosen
        val1_count = max_count

    val1_start = float(val1_range.split('-')[0])

    # --- Step 2: Find resistance zone ---
    threshold = 1.3 * val1_start
    valid_highs = [(k, v) for k, v in high_bucket_counts.items()
                   if v >= 2 and float(k.split('-')[1]) >= threshold]

    if not valid_highs:
        return val1_range, val1_count, -1, -1

    max_count_high = max(v for k, v in valid_highs)
    tied_highs = [(k, v) for k, v in valid_highs if v == max_count_high]

    if len(tied_highs) == 1:
        val2_range, val2_count = tied_highs[0]
    else:
        # Sort tied buckets by end value
        ends = [(float(k.split('-')[1]), k) for k, _ in tied_highs]
        ends.sort()
        bucket_width = get_bucket_width(ends[0][1])
        spread = ends[-1][0] - ends[0][0]

        # Apply tie-break rule
        if spread <= 2 * bucket_width:
            chosen = ends[0][1]  # pick lower range
        else:
            chosen = ends[-1][1]  # pick higher range

        val2_range = chosen
        val2_count = max_count_high

    return val1_range, val1_count, val2_range, val2_count

def get_high_extreme(row):
    if row['type'] == 'Resistance':
        highs = [candle['high'] for candle in row['candles']]
        return min(highs)
    else:  # 'Support'
        lows = [candle['low'] for candle in row['candles']]
        return max(lows)

def get_mean_extreme(row):
    if row['type'] == 'Resistance':
        highs = [candle['high'] for candle in row['candles']]
        return np.mean(highs)
    else:  # 'Support'
        lows = [candle['low'] for candle in row['candles']]
        print(lows)
        return np.mean(lows)

if False:
    print("---------------- Support And Resistance New Short ----------------------")

    snrStocks = []
    snrStocks.extend(stocksSuper45)
    snrStocks.extend(stocksGood45)
    snrStocks.extend(new_super_stocks_1)
    results = []
    res = pd.DataFrame()
    testStocks = ['NSE:MANYAVAR-EQ']
    for scrip in set(snrStocks):
        results.append(sNrFilteredSwingD_18Nov(scrip,30*12*1,0.10))
    print("-----------------------------------------------")
    res = pd.concat(results, ignore_index=True)
    res['buyPrice'] = res['Support']
    res = res.rename(columns={'stockName': 'StockName'})
    res = add_useful_columns(res)
    res['Gain'] = ((res['Resistance'] - res['Support'])/res['Support'])*100


    df_to_write = res
    write_to_google_sheets(f"SupportAndResistance {datetime.today()}", df_to_write)
    for result in results:
        print(result.replace("(", "").replace(")", "").replace("\"", "").replace("'", ""))
    print("-----------------------------------------------")

if False:
    print("---------------- Support And Resistance New Medium ----------------------")

    snrStocks = []
    snrStocks.extend(stocksSuper45)
    snrStocks.extend(stocksGood45)
    snrStocks.extend(new_super_stocks_1)
    results = []
    res = pd.DataFrame()
    testStocks = ['NSE:AWL-EQ']
    for scrip in set(snrStocks):
        results.append(sNrFilteredSwingD_18Nov(scrip,30*12*2.5,0.30))
    print("-----------------------------------------------")
    res = pd.concat(results, ignore_index=True)
    res['buyPrice'] = res['Support']
    res = res.rename(columns={'stockName': 'StockName'})
    res = add_useful_columns(res)
    res['Gain'] = ((res['Resistance'] - res['Support'])/res['Support'])*100


    df_to_write = res
    write_to_google_sheets(f"SupportAndResistance {datetime.today()}", df_to_write)
    for result in results:
        print(result.replace("(", "").replace(")", "").replace("\"", "").replace("'", ""))
    print("-----------------------------------------------")

if False:
    print("---------------- Support And Resistance New Long ----------------------")

    snrStocks = []
    snrStocks.extend(stocksSuper45)
    snrStocks.extend(stocksGood45)
    snrStocks.extend(new_super_stocks_1)
    results = []
    res = pd.DataFrame()
    testStocks = ['NSE:AWL-EQ']
    for scrip in set(snrStocks):
        results.append(sNrFilteredSwingD_18Nov(scrip,30*12*5,0.30))
    print("-----------------------------------------------")
    res = pd.concat(results, ignore_index=True)
    res['buyPrice'] = res['Support']
    res = res.rename(columns={'stockName': 'StockName'})
    res = add_useful_columns(res)
    res['Gain'] = ((res['Resistance'] - res['Support'])/res['Support'])*100


    df_to_write = res
    write_to_google_sheets(f"SupportAndResistance {datetime.today()}", df_to_write)
    for result in results:
        print(result.replace("(", "").replace(")", "").replace("\"", "").replace("'", ""))
    print("-----------------------------------------------")
if False:
    print("---------------- Support And Resistance Month ----------------------")

    snrStocks = []
    snrStocks.extend(stocksSuper45)
    snrStocks.extend(stocksGood45)
    snrStocks.extend(new_super_stocks_1)
    results = []
    res = pd.DataFrame()
    testStocks = ['NSE:GRINDWELL-EQ']
    for scrip in set(testStocks):
        res = pd.concat([res,sNrFilteredSwing(scrip, 24 * 12 * 4)])
        ## results.append(f"{scrip},{sNrFilteredSwing(scrip)}")
    print("-----------------------------------------------")
    res = res[res['count'] > 2] \
        .sort_values(['stockname', 'count'], ascending=[True, False]) \
        .reset_index(drop=True)

    res['RnSLevel'] = res.apply(get_mean_extreme, axis=1)
    res1 = res[['stockname','type','count','RnSLevel']]

    res1['Support'] = -1
    support = pd.DataFrame(columns=['stockname','type','count','RnSLevel'])
    for idx,row in res1[res1['type']=='Resistance'].iterrows():
        support_df = res1[(res1['stockname'] == row['stockname']) & (res1['type'] == 'Support')]
        match = support_df[support_df['RnSLevel'] <= row['RnSLevel'] * 0.85]
        res1.at[idx,'Support'] = match['RnSLevel'].iloc[0] if not match.empty else -1
        res1.at[idx,'count'] = match['count'].iloc[0] if not match.empty else 0 + row['count']

    df_to_write = res1[ (res1['Support'] != -1) & (~res1['stockname'].str.startswith("BSE") )]
    df_to_write['stockname'] = df_to_write['stockname'].str.replace('NSE:','').replace('-EQ','')
    df_to_write['CMP'] = '=IFNA(GOOGLEFINANCE("NSE:" & A2, "PRICE"), "")'
    df_to_write['From Entry'] = '=(((E2-D2)/D2)*100)'
    df_to_write['Sr. No'] = '=XLOOKUP(B2,Sheet3!B:B,Sheet3!A:A,-1,0,1)'
    write_to_google_sheets(f"SupportAndResistance {datetime.today()}", df_to_write)
    print("-----------------------------------------------")

if False:
    print("---------------- Support And Resistance New Nov16 ----------------------")

    snrStocks = []
    snrStocks.extend(stocksSuper45)
    snrStocks.extend(stocksGood45)
    snrStocks.extend(new_super_stocks_1)
    results = []
    res = pd.DataFrame()
    testStocks = ['NSE:GRINDWELL-EQ']
    for scrip in set(snrStocks):
        res = pd.concat([res,sNrFilteredSwing(scrip, 24 * 8 * 1 )])
        ## results.append(f"{scrip},{sNrFilteredSwing(scrip)}")
    print("-----------------------------------------------")
    res = res[res['count'] > 0] \
        .sort_values(['stockname', 'count'], ascending=[True, False]) \
        .reset_index(drop=True)
    res['RnSLevel'] = res.apply(get_mean_extreme, axis=1)
    res1 = res[['stockname','type','count','RnSLevel']]
    res1['Support'] = -1
    support = pd.DataFrame(columns=['stockname','type','count','RnSLevel'])
    for idx,row in res1[res1['type']=='Resistance'].iterrows():
        support_df = res1[(res1['stockname'] == row['stockname']) & (res1['type'] == 'Support')]
        match = support_df[ (support_df['RnSLevel'] >= row['RnSLevel'] * 0.85) & (support_df['RnSLevel'] <= row['RnSLevel'] * 0.90) ]
        res1.at[idx,'Support'] = match['RnSLevel'].iloc[0] if not match.empty else -1
        res1.at[idx,'count'] = match['count'].iloc[0] if not match.empty else 0 + row['count']


    df_to_write = res1[ (res1['Support'] != -1) & (~res1['stockname'].str.startswith("BSE") )]
    df_to_write['stockname'] = df_to_write['stockname'].str.replace('NSE:','').replace('-EQ','')
    df_to_write['CMP'] = ""
    df_to_write['From Entry'] = ""
    df_to_write['Sr. No'] = ''
    write_to_google_sheets(f"SupportAndResistanceShortPeriod {datetime.today()}", df_to_write)
    print("-----------------------------------------------")

if False:
    print("---------------- Support And Resistance Short ----------------------")

    snrStocks = []
    snrStocks.extend(stocksSuper45)
    snrStocks.extend(stocksGood45)
    snrStocks.extend(new_super_stocks_1)
    results = []
    res = pd.DataFrame()
    testStocks = ['NSE:TCS-EQ']
    for scrip in set(snrStocks):
        res = pd.concat([res,sNrFilteredSwing(scrip, 24 * 8 * 1 )])
        ## results.append(f"{scrip},{sNrFilteredSwing(scrip)}")
    print("-----------------------------------------------")
    res = res[res['count'] > 0] \
        .sort_values(['stockname', 'count'], ascending=[True, False]) \
        .reset_index(drop=True)
    res['RnSLevel'] = res.apply(get_mean_extreme, axis=1)
    res1 = res[['stockname','type','count','RnSLevel']]
    res1['Support'] = -1
    support = pd.DataFrame(columns=['stockname','type','count','RnSLevel'])
    for idx,row in res1[res1['type']=='Resistance'].iterrows():
        support_df = res1[(res1['stockname'] == row['stockname']) & (res1['type'] == 'Support')]
        match = support_df[ (support_df['RnSLevel'] >= row['RnSLevel'] * 0.85) & (support_df['RnSLevel'] <= row['RnSLevel'] * 0.90) ]
        res1.at[idx,'Support'] = match['RnSLevel'].iloc[0] if not match.empty else -1
        res1.at[idx,'count'] = match['count'].iloc[0] if not match.empty else 0 + row['count']


    df_to_write = res1[ (res1['Support'] != -1) & (~res1['stockname'].str.startswith("BSE") )]
    df_to_write['stockname'] = df_to_write['stockname'].str.replace('NSE:','').replace('-EQ','')
    df_to_write['CMP'] = ""
    df_to_write['From Entry'] = ""
    df_to_write['Sr. No'] = ''
    write_to_google_sheets(f"SupportAndResistanceShortPeriod {datetime.today()}", df_to_write)
    print("-----------------------------------------------")

if True:
    print("---------------- 20% ki rally ENTRY ----------------------")

    superStrategy = []

    for scrip in set(new_200_stocks_1):
        print("=================>", scrip)
        if scrip not in historicalDataDict:
            historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 800)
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
                exitFoundon = datetime.strptime(item[3]['timestamp'], format_string).strftime("%y/%m/%d")
            rallyFoundon = datetime.strptime(item[0]['timestamp'], format_string).strftime("%y/%m/%d")
            if item[2] is not None:
                entryFoundon = datetime.strptime(item[2]['timestamp'], format_string).strftime("%y/%m/%d")
            if item[4] is not None:
                entryValidTill = datetime.strptime(item[4]['timestamp'], format_string).strftime("%y/%m/%d")
            if item[1] is not None:
                rallyExitOn = datetime.strptime(item[1]['timestamp'], format_string).strftime("%y/%m/%d")
            if item[5] is not None:
                aEntry = datetime.strptime(item[5]['timestamp'], format_string).strftime("%y/%m/%d")
            if item[6] is not None:
                bEntry = datetime.strptime(item[6]['timestamp'], format_string).strftime("%y/%m/%d")
            priceFromEntry = ((item[7]['low'] - item[0]['low']) / item[0]['low']) * 100
            entryPrice = item[0]['low']

            superStrategy.append({
                "StockName": key,
                "rallyFoundon": rallyFoundon,
                "entryFoundon": entryFoundon,
                "exitFoundon": exitFoundon,
                "dayToProfitSinceEntry": dayToProfitSinceEntry,
                "dayToProfitSinceRally": dayToProfitSinceRally,
                "percentGain": percentGain,
                "entryValidTill": entryValidTill,
                "aEntry": aEntry,
                "bEntry": bEntry,
                # "additionalData": additionalData,  # optional
                "priceFromEntry": priceFromEntry,
                "buyPrice": entryPrice
            })

            # additionalData = delivery_data.getCompleteData(rallyFoundon, rallyExitOn,key.replace('NSE:','').replace('-EQ',''))
            """with file_lock:  # Ensure only one thread writes to the file at a time
                with open('/Users/tewani/Downloads/tradingResults/rally-'+formatted_date_time_fileName + '.csv', 'a') as f:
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
                            + "|"
                            + str(priceFromEntry)
                            + "|\n"
                            )"""
    superStrategydf = pd.DataFrame(superStrategy)
    add_useful_columns(superStrategydf)
    write_to_google_sheets("20KiRally-" + formatted_date_time_fileName, superStrategydf)



exit()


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
        print("Checking .................", scrip)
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
    return max(orbDetailOfStock[orbDetailsTempDefinition.index("greenHigh")],
               orbDetailOfStock[orbDetailsTempDefinition.index("redHigh")])


def getOrbLow(orbDetailOfStock):
    return max(orbDetailOfStock[orbDetailsTempDefinition.index("greenLow")],
               orbDetailOfStock[orbDetailsTempDefinition.index("redLow")])


def checkEntry(currentCandle, previousCandle, orbDetailOfStock, stockName, processedList):
    if orbDetailOfStock[orbDetailsTempDefinition.index("greenFound")] == 1 and orbDetailOfStock[
        orbDetailsTempDefinition.index("redFound")] == 1:
        if currentCandle['close'] > currentCandle['open'] and currentCandle['high'] > getOrbHigh(orbDetailOfStock):
            if previousCandle.__len__() != 0 and previousCandle['close'] > previousCandle['open'] and previousCandle[
                'high'] > getOrbHigh(orbDetailOfStock) and previousCandle['high'] <= currentCandle['high'] and \
                    previousCandle['close'] < getOrbHigh(orbDetailOfStock):
                # orbDetailOfStock[orbDetailsTempDefinition.index("SL_2")]
                print("Found an Entry in : ", stockName, orbDetailOfStock, currentCandle)
                if stockName not in processedList:
                    processedList.append(stockName)


def processStopLoss(currentCandle, orbDetailOfStock):
    if currentCandle['close'] < currentCandle['open']:
        orbDetailOfStock[orbDetailsTempDefinition.index("SL_2")] = orbDetailOfStock[
            orbDetailsTempDefinition.index("SL_1")]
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

with open('/Users/tewani/Downloads/Trading - Hemant Jain/Hemant 200 Good stocks list Original.txt', 'r') as file:
    file_content = file.read()

    # Step 2: Split the content based on the comma
    h200 = file_content.split(',')
    h200 = [stock.strip() + '-EQ' for stock in h200]

# Step 3: Trim any leading or trailing whitespace from each word and Step 4: Append `-EQ` to each word
smaEntryFInalMap = {}

if True:
    stocks1 = []
    stocks1.extend(stocksSuper45)
    stocks1.extend(stocksGood45)
    stocks1.extend(stocksDSuper)
    stocks1.extend(stocksS45My)
    for scrip in stocks1:
        historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 800)
        bollinger_band_strategy(historicalDataDict, scrip)
    findingsDataFrame.to_csv('/Users/tewani/Downloads/tradingResults/Bollinger-2207-1.csv')

if True:
    stocks2 = []
    stocks2.extend(stocksDSuper)
    stocks2.extend(stocksSuper45)
    for scrip in stocksDSuper:
        historicalDataDict[scrip] = helper_angel.getHistorical_old(scrip, 1440, 800)
        smaEntriesNew(historicalDataDict, scrip)
        # findStocksWith20PerRally(historicalDataDict, scrip)
        time.sleep(2)

    print("---------------- SMA ENTRY NEW ----------------------")
    set1 = set()
    for scrip in smaEntryFInalMap:
        for item in smaEntryFInalMap[scrip]:
            if str(item) not in set1:
                set1.add(str(item))
                print(scrip, item)
    print("---------------- SMA ENTRY OLD ----------------------")
    set1 = set()
    for scrip in smaEntryMap:
        for item in smaEntryMap[scrip]:
            if str(item) not in set1:
                set1.add(str(item))
                print(scrip, item)

if True:
    print("---------------- 20% ki rally ENTRY ----------------------")
    for key in rallyDetails.keys():
        for item in rallyDetails[key]:
            print(key, item)
    print("stocksGood200 size:", stocksGood200.__sizeof__())
    listof200 = []
    listof200.extend(good200)
    listof200.extend(h200)
    listof200.extend(stocksSuper45)
    listof200.extend(stocksGood45)
    for scrip in listof200:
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
                with open('/Users/tewani/Downloads/tradingResults/result22072024-h200', 'a') as f:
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

exit()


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
        print("Checking .................", scrip)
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
    return max(orbDetailOfStock[orbDetailsTempDefinition.index("greenHigh")],
               orbDetailOfStock[orbDetailsTempDefinition.index("redHigh")])


def getOrbLow(orbDetailOfStock):
    return max(orbDetailOfStock[orbDetailsTempDefinition.index("greenLow")],
               orbDetailOfStock[orbDetailsTempDefinition.index("redLow")])


def checkEntry(currentCandle, previousCandle, orbDetailOfStock, stockName, processedList):
    if orbDetailOfStock[orbDetailsTempDefinition.index("greenFound")] == 1 and orbDetailOfStock[
        orbDetailsTempDefinition.index("redFound")] == 1:
        if currentCandle['close'] > currentCandle['open'] and currentCandle['high'] > getOrbHigh(orbDetailOfStock):
            if previousCandle.__len__() != 0 and previousCandle['close'] > previousCandle['open'] and previousCandle[
                'high'] > getOrbHigh(orbDetailOfStock) and previousCandle['high'] <= currentCandle['high'] and \
                    previousCandle['close'] < getOrbHigh(orbDetailOfStock):
                # orbDetailOfStock[orbDetailsTempDefinition.index("SL_2")]
                print("Found an Entry in : ", stockName, orbDetailOfStock, currentCandle)
                if stockName not in processedList:
                    processedList.append(stockName)


def processStopLoss(currentCandle, orbDetailOfStock):
    if currentCandle['close'] < currentCandle['open']:
        orbDetailOfStock[orbDetailsTempDefinition.index("SL_2")] = orbDetailOfStock[
            orbDetailsTempDefinition.index("SL_1")]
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
