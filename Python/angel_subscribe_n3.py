import datetime
import threading
import time
# from SmartWebsocketv2 import SmartWebSocketV2
from SmartApi import SmartConnect
from SmartApi.smartWebSocketV2 import SmartWebSocketV2

import pyotp
import pandas as pd
from flask import Flask, request
import helper_angel as helper

# PUT MARKET DATA API
api_key = 'G3jTK5St'
username = 'M98891'
password = '8086'  # This is 4 digit MPIN
otp_token = 'YDVEL5XNUK3PYLVRM7U2ZVFNSQ'
totp = pyotp.TOTP(otp_token).now()

obj = SmartConnect(api_key=api_key)
master = obj
print(master)
session = obj.generateSession(username, password, totp)
print(session)

if session['message'] == 'SUCCESS':
    refreshToken = session['data']['refreshToken']
    authToken = session['data']['jwtToken']
    feedToken = obj.getfeedToken()
    print(".........................................")
    print(feedToken)
    print("Connection Successful")
else:
    print(session['message'])

SmartWebSocketV2OBJ = SmartWebSocketV2(authToken, api_key, username, feedToken)

correlation_id = "dft_test1"
action = 1
mode = 1
# token_list = [
#               {"exchangeType": 5, "tokens": []}
#               ]
token_list = [{"exchangeType": 1, "tokens": []},
              {"exchangeType": 2, "tokens": []},
              {"exchangeType": 3, "tokens": []},
              {"exchangeType": 4, "tokens": []},
              {"exchangeType": 5, "tokens": []},
              {"exchangeType": 7, "tokens": []},
              {"exchangeType": 13, "tokens": []}
              ]
symb_token_map = {}
ltpDict = {}

allinst = pd.read_json('https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json')
print(allinst)
allinst.to_csv("angel_master.csv")

intExpiry = helper.getNiftyExpiryDate()
intExpiry_BN = helper.getBankNiftyExpiryDate()
intExpiry_Fin = helper.getFinNiftyExpiryDate()
strikeList = []
symbolList = []

# NIFTY
time.sleep(10)
helper.login_historical()
a = helper.getHistorical("NSE:NIFTY", 1, 1)
nifty_ltp = (a['close'].iloc[-1])
print(nifty_ltp)
b = helper.getHistorical("NSE:BANKNIFTY", 1, 1)
banknifty_ltp = (b['close'].iloc[-1])
print(banknifty_ltp)
c = helper.getHistorical("NSE:FINNIFTY", 1, 1)
finnifty_ltp = (c['close'].iloc[-1])
print(finnifty_ltp)

print(nifty_ltp)
print(banknifty_ltp)
# nifty_ltp = 22000
# banknifty_ltp = 48500

for i in range(-5, 5):
    strike = (int(nifty_ltp / 100) + i) * 100
    strikeList.append(strike)
    strikeList.append(strike + 50)

# Add Index
symbolList.append('NSE:NIFTY')

# Add CE
for strike in strikeList:
    ltp_option = "NFO:NIFTY" + str(intExpiry) + str(strike) + "CE"
    symbolList.append(ltp_option)

# Add PE
for strike in strikeList:
    ltp_option = "NFO:NIFTY" + str(intExpiry) + str(strike) + "PE"
    symbolList.append(ltp_option)

strikeList = []
# BANKNIFTY
for i in range(-5, 5):
    strike = (int(banknifty_ltp / 100) + i) * 100
    strikeList.append(strike)

# Add Index
symbolList.append('NSE:BANKNIFTY')

# Add CE
for strike in strikeList:
    ltp_option = "NFO:BANKNIFTY" + str(intExpiry_BN) + str(strike) + "CE"
    symbolList.append(ltp_option)

# Add PE
for strike in strikeList:
    ltp_option = "NFO:BANKNIFTY" + str(intExpiry_BN) + str(strike) + "PE"
    symbolList.append(ltp_option)

strikeList = []
# FINNifty
for i in range(-5, 5):
    strike = (int(finnifty_ltp / 100) + i) * 100
    strikeList.append(strike)
    strikeList.append(strike + 50)

# Add Index
symbolList.append('NSE:FINNIFTY')

# Add CE
for strike in strikeList:
    ltp_option = "NFO:FINNIFTY" + str(intExpiry_Fin) + str(strike) + "CE"
    symbolList.append(ltp_option)

# Add PE
for strike in strikeList:
    ltp_option = "NFO:FINNIFTY" + str(intExpiry_Fin) + str(strike) + "PE"
    symbolList.append(ltp_option)

symbolList1 = ['NSE:AAVAS-EQ', 'NSE:ABB-EQ', 'NSE:ABBOTINDIA-EQ', 'NSE:ABCAPITAL-EQ', 'NSE:ACC-EQ', 'NSE:AEGISCHEM-EQ',
                                'NSE:AIAENG-EQ', 'NSE:AJANTPHARM-EQ', 'NSE:AKZOINDIA-EQ', 'NSE:ALKEM-EQ', 'NSE:ALKYLAMINE-EQ',
                                'NSE:AMARAJABAT-EQ', 'NSE:AMBUJACEM-EQ', 'NSE:ANDHRAPET-EQ', 'NSE:ANGELONE-EQ', 'NSE:APARINDS-EQ',
                                'NSE:APLAPOLLO-EQ', 'NSE:APLLTD-EQ', 'NSE:ASIANPAINT-EQ', 'NSE:ASTRAL-EQ', 'NSE:ATGL-EQ', 'NSE:ATUL-EQ',
                                'NSE:AUBANK-EQ', 'NSE:AUROPHARMA-EQ', 'NSE:AVANTIFEED-EQ', 'NSE:AXISBANK-EQ', 'NSE:BAJAJ-AUTO-EQ',
                                'NSE:BAJAJCON-EQ', 'NSE:BAJAJFINSV-EQ', 'NSE:BAJAJHLDNG-EQ', 'NSE:BAJFINANCE-EQ', 'NSE:BALAMINES-EQ',
                                'NSE:BALKRISIND-EQ', 'NSE:BALRAMCHIN-EQ', 'NSE:BANKBARODA-EQ', 'NSE:BANKINDIA-EQ', 'NSE:BASF-EQ',
                                'NSE:BAYERCROP-EQ', 'NSE:BCG-EQ', 'NSE:BEL-EQ', 'NSE:BEPL-EQ', 'NSE:BERGEPAINT-EQ', 'NSE:BFINVEST-EQ',
                                'NSE:BSOFT-EQ', 'NSE:CAMS-EQ', 'NSE:CANBK-EQ', 'NSE:CANFINHOME-EQ', 'NSE:CAPLIPOINT-EQ', 'NSE:CARBORUNIV-EQ',
                                'NSE:CASTROLIND-EQ', 'NSE:CDSL-EQ', 'NSE:CENTURYPLY-EQ', 'NSE:CHOLAFIN-EQ', 'NSE:CHOLAHLDNG-EQ',
                                'NSE:CIPLA-EQ', 'NSE:CLEAN-EQ', 'NSE:COALINDIA-EQ', 'NSE:COCHINSHIP-EQ', 'NSE:COFORGE-EQ', 'NSE:COLPAL-EQ',
                                'NSE:CONSOFINVT-EQ', 'NSE:CONSOFINVT-EQ', 'NSE:COROMANDEL-EQ', 'NSE:CRISIL-EQ', 'NSE:CROMPTON-EQ',
                                'NSE:CSBBANK-EQ', 'NSE:CUB-EQ', 'NSE:CUMMINSIND-EQ', 'NSE:CYIENT-EQ', 'NSE:DABUR-EQ', 'NSE:DCBBANK-EQ',
                                'NSE:DCMSHRIRAM-EQ', 'NSE:DEEPAKNTR-EQ', 'NSE:DHANUKA-EQ', 'NSE:DIVISLAB-EQ', 'NSE:DRREDDY-EQ', 'NSE:DVL-EQ',
                                'NSE:ECLERX-EQ', 'NSE:EDELWEISS-EQ', 'NSE:EICHERMOT-EQ', 'NSE:EIDPARRY-EQ', 'NSE:EMAMILTD-EQ',
                                'NSE:ENDURANCE-EQ', 'NSE:EPL-EQ', 'NSE:EQUITAS-EQ', 'NSE:EQUITASBNK-EQ', 'NSE:ERIS-EQ', 'NSE:ESCORTS-EQ',
                                'NSE:EXIDEIND-EQ', 'NSE:FDC-EQ', 'NSE:FEDERALBNK-EQ', 'NSE:FINCABLES-EQ', 'NSE:FINPIPE-EQ', 'NSE:FSL-EQ',
                                'NSE:GAEL-EQ', 'NSE:GALAXYSURF-EQ', 'NSE:GHCL-EQ', 'NSE:GILLETTE-EQ', 'NSE:GLAND-EQ', 'NSE:GLAXO-EQ',
                                'NSE:GLS-EQ', 'NSE:GNFC-EQ', 'NSE:GODFRYPHLP-EQ', 'NSE:GODREJCP-EQ', 'NSE:GPIL-EQ', 'NSE:GRANULES-EQ',
                                'NSE:GRINDWELL-EQ', 'NSE:GSPL-EQ', 'NSE:GUJGASLTD-EQ', 'NSE:GULFOILLUB-EQ', 'NSE:HAL-EQ', 'NSE:HAVELLS-EQ',
                                'NSE:HCLTECH-EQ', 'NSE:HDFC-EQ', 'NSE:HDFCAMC-EQ', 'NSE:HDFCAMC-EQ', 'NSE:HDFCBANK-EQ', 'NSE:HDFCLIFE-EQ',
                                'NSE:HEIDELBERG-EQ', 'NSE:HEROMOTOCO-EQ', 'NSE:HFCL-EQ', 'NSE:HGS-EQ', 'NSE:HIL-EQ', 'NSE:HINDUNILVR-EQ',
                                'NSE:HINDZINC-EQ', 'NSE:HONAUT-EQ', 'NSE:HUDCO-EQ', 'NSE:IBULHSGFIN-EQ', 'NSE:ICICIBANK-EQ', 'NSE:ICICIGI-EQ',
                                'NSE:IDBI-EQ', 'NSE:IEX-EQ', 'NSE:IGL-EQ', 'NSE:IGPL-EQ', 'NSE:IIFL-EQ', 'NSE:IIFLSEC-EQ', 'NSE:IIFLSEC-EQ',
                                'NSE:IIFLWAM-EQ', 'NSE:INDIAMART-EQ', 'NSE:INDIANB-EQ', 'NSE:INDUSINDBK-EQ', 'NSE:INEOSSTYRO-EQ',
                                'NSE:INFY-EQ', 'NSE:INTELLECT-EQ', 'NSE:IOB-EQ', 'NSE:IOLCP-EQ', 'NSE:IPCALAB-EQ', 'NSE:IRCTC-EQ',
                                'NSE:IRFC-EQ', 'NSE:ISEC-EQ', 'NSE:ITC-EQ', 'NSE:J&KBANK-EQ', 'NSE:JBCHEPHARM-EQ', 'NSE:JINDALPHOT-EQ',
                                'NSE:JINDALPOLY-EQ', 'NSE:JMFINANCIL-EQ', 'NSE:JPOLYINVST-EQ', 'NSE:JSLHISAR-EQ', 'NSE:KAJARIACER-EQ',
                                'NSE:KANSAINER-EQ', 'NSE:KARURVYSYA-EQ', 'NSE:KCP-EQ', 'NSE:KEI-EQ', 'NSE:KIMS-EQ', 'NSE:KIOCL-EQ',
                                'NSE:KIRLFER-EQ', 'NSE:KIRLOSIND-EQ', 'NSE:KIRLOSIND-EQ', 'NSE:KOTAKBANK-EQ', 'NSE:KPRMILL-EQ', 'NSE:KRBL-EQ',
                                'NSE:KSCL-EQ', 'NSE:KSL-EQ', 'NSE:KTKBANK-EQ', 'NSE:L&TFH-EQ', 'NSE:LALPATHLAB-EQ', 'NSE:LGBBROSLTD-EQ',
                                'NSE:LICHSGFIN-EQ', 'NSE:LINDEINDIA-EQ', 'NSE:LTI-EQ', 'NSE:LTTS-EQ', 'NSE:LUXIND-EQ', 'NSE:MAHABANK-EQ',
                                'NSE:MAITHANALL-EQ', 'NSE:MANALIPETC-EQ', 'NSE:MANAPPURAM-EQ', 'NSE:MARICO-EQ', 'NSE:MARKSANS-EQ',
                                'NSE:MASTEK-EQ', 'NSE:MAZDOCK-EQ', 'NSE:METROPOLIS-EQ', 'NSE:MFSL-EQ', 'NSE:MFSL-EQ', 'NSE:MGL-EQ',
                                'NSE:MINDTREE-EQ', 'NSE:MOL-EQ', 'NSE:MOTILALOFS-EQ', 'NSE:MPHASIS-EQ', 'NSE:MUTHOOTFIN-EQ',
                                'NSE:NAM-INDIA-EQ', 'NSE:NAM-INDIA-EQ', 'NSE:NAVINFLUOR-EQ', 'NSE:NBCC-EQ', 'NSE:NESTLEIND-EQ', 'NSE:NMDC-EQ',
                                'NSE:OFSS-EQ', 'NSE:ORIENTCEM-EQ', 'NSE:PAGEIND-EQ', 'NSE:PANAMAPET-EQ', 'NSE:PCBL-EQ', 'NSE:PERSISTENT-EQ',
                                'NSE:PETRONET-EQ', 'NSE:PFC-EQ', 'NSE:PFIZER-EQ', 'NSE:PGHH-EQ', 'NSE:PIDILITIND-EQ', 'NSE:PIIND-EQ',
                                'NSE:PNB-EQ', 'NSE:PNBGILTS-EQ', 'NSE:PNBHOUSING-EQ', 'NSE:POLYCAB-EQ', 'NSE:POLYPLEX-EQ',
                                'NSE:PRINCEPIPE-EQ', 'NSE:RADICO-EQ', 'NSE:RATNAMANI-EQ', 'NSE:RECLTD-EQ', 'NSE:REDINGTON-EQ',
                                'NSE:RELAXO-EQ', 'NSE:REPCOHOME-EQ', 'NSE:RITES-EQ', 'NSE:SANOFI-EQ', 'NSE:SBICARD-EQ', 'NSE:SBILIFE-EQ',
                                'NSE:SBIN-EQ', 'NSE:SCHAEFFLER-EQ', 'NSE:SFL-EQ', 'NSE:SHARDACROP-EQ', 'NSE:SHREECEM-EQ', 'NSE:SHRIRAMCIT-EQ',
                                'NSE:SHYAMMETL-EQ', 'NSE:SJVN-EQ', 'NSE:SKFINDIA-EQ', 'NSE:SONACOMS-EQ', 'NSE:SONATSOFTW-EQ', 'NSE:SOTL-EQ',
                                'NSE:SRF-EQ', 'NSE:SRTRANSFIN-EQ', 'NSE:SUMICHEM-EQ', 'NSE:SUNDARMFIN-EQ', 'NSE:SUNDRMFAST-EQ',
                                'NSE:SUNTV-EQ', 'NSE:SUPPETRO-EQ', 'NSE:SUPRAJIT-EQ', 'NSE:SUPREMEIND-EQ', 'NSE:SUULD-EQ', 'NSE:SUVENPHAR-EQ',
                                'NSE:TANLA-EQ', 'NSE:TATAELXSI-EQ', 'NSE:TATAMETALI-EQ', 'NSE:TCS-EQ', 'NSE:TECHM-EQ', 'NSE:THYROCARE-EQ',
                                'NSE:TINPLATE-EQ', 'NSE:TIRUMALCHM-EQ', 'NSE:TRITURBINE-EQ', 'NSE:TRIVENI-EQ', 'NSE:TTKPRESTIG-EQ',
                                'NSE:UCOBANK-EQ', 'NSE:ULTRACEMCO-EQ', 'NSE:UNIONBANK-EQ', 'NSE:UTIAMC-EQ', 'NSE:UTIAMC-EQ',
                                'NSE:VAIBHAVGBL-EQ', 'NSE:VENKEYS-EQ', 'NSE:VGUARD-EQ', 'NSE:VHL-EQ', 'NSE:VINATIORGA-EQ',
                                'NSE:VLSFINANCE-EQ', 'NSE:VOLTAS-EQ', 'NSE:VSTIND-EQ', 'NSE:WELCORP-EQ', 'NSE:WHIRLPOOL-EQ', 'NSE:WIPRO-EQ'
               ,'NSE:HDFCBANK-EQ','NSE:ICICIBANK-EQ','NSE:AXISBANK-EQ','NSE:KOTAKBANK-EQ','NSE:HDFC-EQ','NSE:BAJFINANCE-EQ','NSE:ICICIGI-EQ','NSE:HDFCLIFE-EQ','NSE:BAJAJFINSV-EQ','NSE:ICICIPRULI-EQ','NSE:HDFCAMC-EQ','NSE:NAM_INDIA-EQ','NSE:PGHH-EQ','NSE:MARICO-EQ','NSE:COLPAL-EQ','NSE:HINDUNILVR-EQ','NSE:BAJAJHLDNG-EQ','NSE:DABUR-EQ','NSE:NESTLEIND-EQ','NSE:ITC-EQ','NSE:ASIANPAINT-EQ','NSE:BERGEPAINT-EQ','NSE:KANSAINER-EQ','NSE:AKZOINDIA-EQ','NSE:TITAN-EQ','NSE:BATAINDIA-EQ','NSE:PAGEIND-EQ','NSE:WHIRLPOOL-EQ','NSE:HAVELLS-EQ','NSE:TCS-EQ','NSE:INFY-EQ','NSE:HCLTECH-EQ','NSE:WIPRO-EQ','NSE:ABBOTINDIA-EQ','NSE:GLAXO-EQ','NSE:SANOFI-EQ','NSE:PFIZER-EQ','NSE:PIDILITIND-EQ','NSE:GILLETTE-EQ','NSE:NIFTYBEES-EQ','NSE:BANKBEES-EQ','NSE:AXISBANK-EQ','NSE:BAJAJ_AUTO-EQ','NSE:UTLTRACEMCO-EQ','NSE:AMBUJACEM-EQ']
symbolList = ['NSE:ANGELONE-EQ','NSE:AARTIIND-EQ','NSE:BIOCON-EQ','NSE:TATACHEM-EQ','NSE:INDUSTOWER-EQ','NSE:ADANIENT-EQ','NSE:MOTHERSON-EQ','NSE:UPL-EQ','NSE:ASTRAL-EQ','NSE:HAL-EQ','NSE:JKCEMENT-EQ','NSE:BEL-EQ','NSE:CHAMBLFERT-EQ','NSE:ABBOTINDIA-EQ','NSE:DIVISLAB-EQ','NSE:HINDALCO-EQ','NSE:GMRINFRA-EQ','NSE:IGL-EQ','NSE:ULTRACEMCO-EQ','NSE:ACC-EQ','NSE:HAVELLS-EQ','NSE:ZEEL-EQ','NSE:WIPRO-EQ','NSE:ABFRL-EQ','NSE:ABCAPITAL-EQ','NSE:BSOFT-EQ','NSE:TATASTEEL-EQ','NSE:GNFC-EQ','NSE:MCX-EQ','NSE:SAIL-EQ','NSE:RAMCOCEM-EQ','NSE:HDFCBANK-EQ','NSE:DEEPAKNTR-EQ','NSE:SBIN-EQ','NSE:BANKBARODA-EQ']
## deepak modified
## Original Line
# symbolList = symbolList + symbolList1
## New Line
symbolList = symbolList1
print("BELOW IS THE COMPLETE INSTRUMENT LIST")
print(symbolList)

df = pd.DataFrame()

print("!! Started getltpDict.py !!")

app = Flask(__name__)


@app.route('/')
def hello_world():
    return 'Hello World'


@app.route('/ltp')
def getLtp():
    global ltpDict
    print(ltpDict)
    ltp = -1
    instrumet = request.args.get('instrument')
    try:
        ltp = ltpDict[instrumet]
    except Exception as e:
        print("EXCEPTION occured while getting ltpDict()")
        print(e)
    return str(ltp)


def get_tokens(symbols):
    for h in range(len(symbols)):
        if symbols[h][4:] == "NIFTY":
            temp_token = 99926000
            exch = 1
            symb_token_map[str(temp_token)] = symbols[h]
            token_list[exch - 1]['tokens'].append(temp_token)
        elif symbols[h][4:] == "BANKNIFTY":
            temp_token = 99926009
            exch = 1
            symb_token_map[str(temp_token)] = symbols[h]
            token_list[exch - 1]['tokens'].append(temp_token)
        elif symbols[h][4:] == "FINNIFTY":
            temp_token = 99926037
            exch = 1
            symb_token_map[str(temp_token)] = symbols[h]
            token_list[exch - 1]['tokens'].append(temp_token)
        else:
            try:
                print(symbols[h])
                temp_exp = \
                allinst[(allinst['symbol'] == symbols[h][4:]) & (allinst['exch_seg'] == symbols[h][:3])]['expiry'].iloc[
                    0]
                temp_token = \
                allinst[(allinst['symbol'] == symbols[h][4:]) & (allinst['exch_seg'] == symbols[h][:3])]['token'].iloc[
                    0]
                # print(h,"TEMP EXP: ", temp_exp, "TEMP TOKEN: ", temp_token)
                if temp_exp == "":
                    exch = get_exch_type(symbols[h], 'NO')
                else:
                    exch = get_exch_type(symbols[h], 'YES')

                symb_token_map[str(temp_token)] = symbols[h]

                token_list[exch - 1]['tokens'].append(temp_token)
                print(temp_token)
            except IndexError as e:
                print("Skipping", symbols[h])


def get_tokens2(symbols):
    for h in range(len(symbols)):
        for i in range(len(allinst)):
            if allinst['symbol'][i] == symbols[h][4:] and allinst['exch_seg'][i] == symbols[h][:3]:
                if allinst['expiry'][i] == "":
                    exch = get_exch_type(symbols[h], 'NO')
                else:
                    exch = get_exch_type(symbols[h], 'YES')
                # print(exch)
                # symbol_token=allinst['token'][i]
                symb_token_map[str(allinst['token'][i])] = symbols[h]
                token_list[exch - 1]['tokens'].append(allinst['token'][i])
                print(allinst['token'][i])


def get_exch_type(symbol, exp):
    if exp == 'NO':
        if symbol[:3] == 'NSE':
            return 1
        elif symbol[:3] == 'BSE':
            return 3
    if exp == 'YES':
        if symbol[:3] == 'NFO':
            return 2
        elif symbol[:3] == 'BSE':
            return 4
        elif symbol[:3] == 'MCX':
            return 5
        elif symbol[:3] == 'NCDEX':
            return 6
        elif symbol[:3] == 'CDS':
            return 7


def callhi():
    print("Hi" + df)


def connectFeed(SmartWebSocketV2):
    try:
        print("AAAAAA")

        def on_data(ws, msg):
            print("ON DATA")
            try:
                # print("Ticksr: {}".format(msg))
                # tickMessageArray=[]
                # tickMessageArray.append(msg)
                # print(msg['last_traded_price'])
                ltpDict[symb_token_map[str(msg['token'])]] = msg['last_traded_price'] / 100
                print('Symbol: ', symb_token_map[str(msg['token'])], ',  ', 'Token: ', msg['token'], ',  ', 'LTP: ',
                      msg['last_traded_price'] / 100)
                # global tokenList
                # tickerDataFrame = pd.DataFrame(tickMessageArray,columns=['token', 'exchange_timestamp', 'last_traded_price'])
                # #tickerDataFrame['exchange_timestamp'] = pd.to_datetime(tickerDataFrame['exchange_timestamp'], unit='ms').dt.tz_localize("Asia/Kolkata")
                # tickerDataFrame['exchange_timestamp']=pd.to_datetime(tickerDataFrame['exchange_timestamp'], unit='ms').dt.tz_localize('UTC').dt.tz_convert('Asia/Kolkata').dt.time
                # tickerDataFrame['last_traded_price'] = tickerDataFrame['last_traded_price'] /100
                # print(tickerDataFrame.iloc[-1].tolist())
                # print(str(tokenList[0])[:-2])
                # print(tickerDataFrame['token'][0])
                # print(tickerDataFrame['last_traded_price'])
                # print(tickerDataFrame)

                # sheet[f'c{i+2}'].value = '25489'
                # print('hello')
                # print(tickerDataFrame['token'])
            except Exception as e:
                ltpDict[symb_token_map[str(msg['token'])]] = -1
                print(e)

        def on_message(ws, message):
            print("ON MESSAGE")
            print("Ticks1: {}".format(message))

        def on_open(ws):
            print("on open1")
            SmartWebSocketV2.subscribe(correlation_id, mode, token_list)

        def on_error(ws, error):
            print("ON ERROR")
            print(ws, error)

        def on_close(ws):
            print("ON CLOSE")
            print(ws)
    except Exception as e:
        print(e)

    # Assign the callbacks.
    SmartWebSocketV2.on_data = on_data
    SmartWebSocketV2._on_open = on_open
    SmartWebSocketV2._on_message = on_message
    SmartWebSocketV2._on_error = on_error
    SmartWebSocketV2._on_close = on_close
    threading.Thread(target=SmartWebSocketV2.connect).start()


def startServer():
    print("Inside startServer()")
    app.run(host='0.0.0.0', port=4000)


print("------------------------------- Printing Symbol List : ",symbolList)
get_tokens(symbolList)
print("------------------------------- Printing Token List : ",token_list)

# token_list = [{"exchangeType": 5, "tokens": ["255000"]}]
# print(token_list)
# try:
t1 = threading.Thread(target=startServer)
t1.start()
connectFeed(SmartWebSocketV2OBJ)
# except Exception as e:
#     print(e)


while True:
    df.head()
    time.sleep(2)
