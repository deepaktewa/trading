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

# from SmartWebsocketv2 import SmartWebSocketV2

from SmartApi import SmartConnect
import datetime
import time
import requests
from datetime import timedelta
from pytz import timezone
import pandas as pd
import pyotp
import traceback

######PIVOT POINTS##########################
####################__INPUT__#####################

trading_api_key = 'OxFxaJaa'
hist_api_key = 'OxFxaJaa'
username = 'D58845590'
password = '4044'  # This is 4 digit MPIN
otp_token = '2GMIXLNUFLKYK4ASSVPGIF4ANE'
allinst = pd.read_json('https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json')

# Load angel_master.csv for indices with AMXIDX instrument type
try:
    angel_master = pd.read_csv('angel_master.csv', low_memory=False)
    print(f"✅ Loaded angel_master.csv with {len(angel_master)} instruments")
except Exception as e:
    angel_master = pd.DataFrame()
    print(f"⚠️ Could not load angel_master.csv: {e}")

# Load nse_indices.csv with pre-mapped tokens for all NSE indices
try:
    nse_indices_df = pd.read_csv('nse_indices.csv')
    print(f"✅ Loaded nse_indices.csv with {len(nse_indices_df)} indices")
except Exception as e:
    nse_indices_df = pd.DataFrame()
    print(f"⚠️ Could not load nse_indices.csv: {e}")

hist_obj = None  # module-level global

def get_hist_obj():
    return hist_obj

"""def login_trading_old():
    global trading_obj
    totp = pyotp.TOTP(otp_token).now()

    trading_obj = SmartConnect(api_key=trading_api_key)
    trading_session = trading_obj.generateSession(username, password, totp)
    print(trading_session)

    if trading_session['message'] == 'SUCCESS':
        trading_refreshToken = trading_session['data']['refreshToken']  # till here
        # trading_authToken = trading_session['data']['jwtToken']
        # trading_feedToken=trading_obj.getfeedToken()
        # print(".........................................")
        # print(trading_feedToken)
        # print("Connection Successful")
    else:
        print(trading_session['message'])

    # SmartWebSocketV2OBJ = SmartWebSocketV2(trading_authToken, trading_api_key, username, trading_feedToken)
"""

"""def login_historical_old():
    global hist_obj
    totp = pyotp.TOTP(otp_token).now()
    hist_obj = SmartConnect(api_key=hist_api_key)
    hist_session = hist_obj.generateSession(username, password, totp)
    print(hist_session)

    if hist_session['message'] == 'SUCCESS':
        hist_refreshToken = hist_session['data']['refreshToken']
        # hist_authToken = hist_session['data']['jwtToken']
        # hist_feedToken=hist_obj.getfeedToken()
        # print(".........................................")
        # print(hist_feedToken)
        # print("Connection Successful")
    else:
        print(hist_session['message'])"""



import time
import pyotp

def is_market_open():
    """
    Check if today is a trading day by checking if it's a weekend.
    For more accuracy, you'd need to check NSE holiday calendar.
    """
    import datetime
    today = datetime.datetime.now()
    
    # Check if weekend (Saturday=5, Sunday=6)
    if today.weekday() >= 5:
        return False, "Weekend"
    
    # TODO: Check NSE holiday calendar for public holidays
    # For now, assume weekdays are trading days
    return True, "Trading day"

def is_market_hours():
    """
    Check if current time is within market hours (9:15 AM - 3:30 PM IST).
    """
    import datetime
    from pytz import timezone
    
    ist = timezone('Asia/Kolkata')
    now = datetime.datetime.now(ist)
    
    market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)
    
    if market_open <= now <= market_close:
        return True, f"Market open (current time: {now.strftime('%H:%M:%S')})"
    else:
        return False, f"Market closed (current time: {now.strftime('%H:%M:%S')})"

def login_historical():
    global hist_obj
    clean_otp = otp_token.replace(" ", "").strip()

    # Create object ONCE — not inside the retry loop
    hist_obj = SmartConnect(api_key=hist_api_key)

    for attempt in range(3):
        try:
            totp_obj = pyotp.TOTP(clean_otp)

            # Avoid TOTP boundary
            seconds_into_cycle = time.time() % 30
            if seconds_into_cycle > 27 or seconds_into_cycle < 3:
                wait = (3 - seconds_into_cycle) % 30
                print(f"Waiting {wait:.1f}s to avoid TOTP boundary...")
                time.sleep(wait)

            totp = totp_obj.now()
            print(f"Attempt {attempt+1}: Using TOTP {totp}, cycle position: {time.time() % 30:.1f}s")

            hist_session = hist_obj.generateSession(username, password, totp)

            if hist_session.get('status'):
                data = hist_session['data']

                jwt_token     = data['jwtToken']
                refresh_token = data['refreshToken']
                feed_token    = data['feedToken']  # ← use from session data directly
                clean_jwt = jwt_token.replace("Bearer ", "").strip()
                # Set all tokens
                hist_obj.setAccessToken(clean_jwt)
                hist_obj.setRefreshToken(refresh_token)
                hist_obj.setFeedToken(feed_token)
                print(f"DEBUG raw jwt_token: '{jwt_token[:30]}'")
                print(f"DEBUG access_token after set: '{hist_obj.access_token[:30]}'")
                print(f"DEBUG requestHeaders: {hist_obj.requestHeaders()}")
                print(f"DEBUG token set: {hist_obj.access_token[:30]}")
                # ← Correct attribute name is access_token, not _access_token
                print(f"DEBUG after login - hist_obj id: {id(hist_obj)}")
                print(f"DEBUG token set: {hist_obj.access_token[:20] if hist_obj.access_token else 'EMPTY'}")
                print(f"✓ Login Successful on attempt {attempt+1}")
                return True

            else:
                print(f"✗ Attempt {attempt+1} failed: {hist_session.get('message')}")
                remaining = 30 - (time.time() % 30)
                time.sleep(remaining + 1)

        except Exception as e:
            print(f"✗ Attempt {attempt+1} exception: {e}")
            time.sleep(2)

    print("All login attempts failed.")
    return False


def login_trading():
    global trading_obj
    # 1. Clean the otp_token
    clean_otp = otp_token.replace(" ", "").strip()
    
    print(f"DEBUG: My Trading token is '{clean_otp}' and its length is {len(clean_otp)}")
    
    # 2. Initialize the SmartConnect object
    trading_obj = SmartConnect(api_key=trading_api_key)
    
    # 3. Generate TOTP
    totp = pyotp.TOTP(clean_otp).now()
    
    # 4. Generate Session
    trading_session = trading_obj.generateSession(username, password, totp)
    
    if trading_session.get('status'):
        # 5. Capture and set the JWT Token
        trading_authToken = trading_session['data']['jwtToken']
        trading_obj.setAccessToken(trading_authToken)
        print("Trading Login Successful!")
    else:
        print(f"Trading Login Failed: {trading_session.get('message')}")   

def get_tokens(symbols):
    """
    Get token for a ticker symbol. Priority order:
    1. nse_indices.csv - Pre-mapped NSE indices with correct tokens
    2. Hardcoded main indices (NIFTY, BANKNIFTY, FINNIFTY) - for backward compatibility
    3. allinst (online JSON) - PRIMARY source for stocks and most indices
    4. Auto-fallback for alternative series (-SM, -BE, -BZ, -BL, -IV)
    5. angel_master.csv - FALLBACK for stocks not in online JSON
    """
    
    # PRIORITY 1: Check nse_indices.csv for indices
    if not nse_indices_df.empty:
        # Extract the clean symbol name from ticker like "NSE:Nifty 50-EQ" -> "Nifty 50"
        symbol_clean = symbols[4:]  # Remove "NSE:"
        if symbol_clean.endswith('-EQ'):
            symbol_clean = symbol_clean[:-3]  # Remove "-EQ"
        
        # Try to match against 'NSE Ticker' column (case-insensitive)
        match = nse_indices_df[nse_indices_df['NSE Ticker'].str.upper() == symbol_clean.upper()]
        
        if not match.empty:
            token = int(match.iloc[0]['AngelOne Token'])
            index_name = match.iloc[0]['Index Name']
            print(f"✅ Token for {symbols}: {token} (from nse_indices.csv - {index_name})")
            return token
    
    # PRIORITY 2: Hardcoded main indices (for backward compatibility)
    if symbols[4:] == "NIFTY":
        print(f"✅ Token for {symbols}: 99926000 (hardcoded NIFTY)")
        return 99926000
    elif symbols[4:] == "BANKNIFTY":
        print(f"✅ Token for {symbols}: 99926009 (hardcoded BANKNIFTY)")
        return 99926009
    elif symbols[4:] == "FINNIFTY":
        print(f"✅ Token for {symbols}: 99926037 (hardcoded FINNIFTY)")
        return 99926037
    
    # PRIORITY 3: Check allinst (online JSON) for stocks and indices
    # Keep the original simple logic that was working before
    symbol_from_ticker = symbols[4:]  # Extract everything after "NSE:" (includes -EQ, -SM, etc.)
    
    for i in range(len(allinst)):
        if allinst['symbol'][i] == symbol_from_ticker and allinst['exch_seg'][i] == symbols[:3]:
            if allinst['expiry'][i] == "":
                exch = get_exch_type(symbols, 'NO')
            else:
                exch = get_exch_type(symbols, 'YES')
            token = allinst['token'][i]
            print(f"✅ Token for {symbols}: {token} (from allinst online JSON)")
            return token
    
    # Auto-fallback: If -EQ not found, try common alternative series
    if symbols.endswith('-EQ'):
        base_symbol = symbol_from_ticker[:-3]  # Remove '-EQ'
        alternative_series = ['-SM', '-BE', '-BZ', '-BL', '-IV', '-ST', '-RR']  # Common NSE series (added -ST for staged trading, -RR for rights renounced)
        
        for series_suffix in alternative_series:
            alt_symbol = base_symbol + series_suffix
            for i in range(len(allinst)):
                if allinst['symbol'][i] == alt_symbol and allinst['exch_seg'][i] == symbols[:3]:
                    if allinst['expiry'][i] == "":
                        exch = get_exch_type(symbols, 'NO')
                    else:
                        exch = get_exch_type(symbols, 'YES')
                    token = allinst['token'][i]
                    print(f"✅ Token for {symbols}: {token} (from allinst, auto-fallback to {series_suffix})")
                    print(f"   💡 Original requested {symbol_from_ticker} but found as {alt_symbol}")
                    return token
    
    # FALLBACK: Check angel_master.csv for indices not in online JSON (AMXIDX instrument type)
    if not angel_master.empty:
        # Match by symbol name (e.g., "Nifty Bank" for "NSE:Nifty Bank-EQ")
        symbol_clean = symbols[4:-3] if symbols.endswith("-EQ") else symbols[4:]  # Remove "NSE:" and "-EQ"
        
        # Try exact match on 'name' column
        match = angel_master[
            (angel_master['name'] == symbol_clean) & 
            (angel_master['instrumenttype'] == 'AMXIDX')
        ]
        
        if not match.empty:
            token = match.iloc[0]['token']
            print(f"✅ Token for {symbols}: {token} (from angel_master.csv FALLBACK, 'name' column)")
            return token
        
        # Try case-insensitive match on 'name' column
        match = angel_master[
            (angel_master['name'].str.lower() == symbol_clean.lower()) & 
            (angel_master['instrumenttype'] == 'AMXIDX')
        ]
        
        if not match.empty:
            token = match.iloc[0]['token']
            print(f"✅ Token for {symbols}: {token} (from angel_master.csv FALLBACK, case-insensitive)")
            return token
        
        # Try match on 'symbol' column (uppercase)
        symbol_upper = symbol_clean.upper()
        match = angel_master[
            (angel_master['symbol'] == symbol_upper) & 
            (angel_master['instrumenttype'] == 'AMXIDX')
        ]
        
        if not match.empty:
            token = match.iloc[0]['token']
            print(f"✅ Token for {symbols}: {token} (from angel_master.csv FALLBACK, 'symbol' column)")
            return token
    
    # ADDITIONAL FALLBACK: Check angel_master.csv for regular stocks (not just AMXIDX)
    # This handles stocks missing from online JSON but present in angel_master.csv
    if not angel_master.empty and symbols.startswith('NSE:'):
        symbol_from_ticker_clean = symbols[4:]  # e.g., "HERCULES-EQ"
        
        # Try exact match on 'symbol' column with same exchange
        match = angel_master[
            (angel_master['symbol'] == symbol_from_ticker_clean) & 
            (angel_master['exch_seg'] == 'NSE')
        ]
        
        if not match.empty:
            token = match.iloc[0]['token']
            print(f"✅ Token for {symbols}: {token} (from angel_master.csv, stock fallback)")
            print(f"   💡 Stock not found in online JSON but available in angel_master.csv")
            return token
    
    # BSE FALLBACK: If NSE not found, try BSE exchange
    if symbols.startswith('NSE:'):
        bse_symbol = 'BSE:' + symbols[4:]  # Replace NSE: with BSE:
        symbol_from_ticker_bse = bse_symbol[4:]  # Remove BSE: prefix
        
        for i in range(len(allinst)):
            if allinst['symbol'][i] == symbol_from_ticker_bse and allinst['exch_seg'][i] == 'BSE':
                if allinst['expiry'][i] == "":
                    exch = get_exch_type(bse_symbol, 'NO')
                else:
                    exch = get_exch_type(bse_symbol, 'YES')
                token = allinst['token'][i]
                print(f"✅ Token for {symbols}: {token} (from allinst, BSE fallback)")
                print(f"   💡 NSE symbol not found, using BSE:{symbol_from_ticker_bse} instead")
                return token
    
    # If nothing found, collect partial matches for debugging
    matches = []
    symbol_search = symbols[4:]  # What we searched for
    for i in range(len(allinst)):
        if symbol_search.replace('-EQ', '').lower() in str(allinst['symbol'][i]).lower():
            matches.append(f"{allinst['symbol'][i]} ({allinst['exch_seg'][i]})")
    
    # Log error with debugging info
    print(f"❌ ERROR: Token not found for {symbols}")
    print(f"   Checked: hardcoded indices, allinst (NSE/BSE), angel_master.csv (AMXIDX fallback)")
    print(f"   Searched for: exch='{symbols[:3]}', symbol='{symbol_search}'")
    if matches:
        print(f"   💡 Similar symbols found in allinst: {matches[:5]}")
    else:
        print(f"   ⚠️ No similar symbols found - stock may be delisted or symbol incorrect")
    return None

def get_multiple_tokens(symbols_list):
    res = {}
    for sym in symbols_list:
        s = sym[4:]
        if s == "NIFTY": res[sym] = "99926000"
        elif s == "BANKNIFTY": res[sym] = "99926009"
        elif s == "FINNIFTY": res[sym] = "99926037"
    
    if not hasattr(get_multiple_tokens, '_token_map'):
        get_multiple_tokens._token_map = dict(zip(allinst['exch_seg'] + ":" + allinst['symbol'], allinst['token']))
        
    for sym in symbols_list:
        if sym not in res:
            res[sym] = str(get_multiple_tokens._token_map.get(sym, ""))
            
    return res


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


def getNiftyExpiryDate():
    nifty_expiry = {
        datetime.datetime(2023, 11, 16).date(): "16NOV23",
        datetime.datetime(2023, 11, 23).date(): "23NOV23",
        datetime.datetime(2023, 11, 30).date(): "30NOV23",
        datetime.datetime(2023, 12, 7).date(): "07DEC23",
        datetime.datetime(2023, 12, 14).date(): "14DEC23",
        datetime.datetime(2023, 12, 21).date(): "21DEC23",
        datetime.datetime(2023, 12, 28).date(): "28DEC23",
        datetime.datetime(2024, 1, 4).date(): "04JAN24",
        datetime.datetime(2024, 1, 11).date(): "11JAN24",
        datetime.datetime(2024, 1, 18).date(): "18JAN24",
        datetime.datetime(2024, 1, 25).date(): "25JAN24",
        datetime.datetime(2024, 2, 1).date(): "01FEB24",
        datetime.datetime(2024, 2, 8).date(): "08FEB24",
        datetime.datetime(2024, 2, 15).date(): "15FEB24",
        datetime.datetime(2024, 2, 22).date(): "22FEB24",
        datetime.datetime(2024, 2, 29).date(): "29FEB24",
        datetime.datetime(2024, 3, 7).date(): "07MAR24",
        datetime.datetime(2024, 3, 14).date(): "14MAR24",
        datetime.datetime(2024, 3, 21).date(): "21MAR24",
        datetime.datetime(2024, 3, 28).date(): "28MAR24",
        datetime.datetime(2024, 4, 4).date(): "04APR24",
        datetime.datetime(2024, 4, 10).date(): "10APR24",
        datetime.datetime(2024, 4, 18).date(): "18APR24",
        datetime.datetime(2024, 4, 25).date(): "25APR24",
        datetime.datetime(2024, 5, 2).date(): "02MAY24",
        datetime.datetime(2024, 5, 9).date(): "09MAY24",
        datetime.datetime(2024, 5, 16).date(): "16MAY24",
        datetime.datetime(2024, 5, 23).date(): "23MAY24",
        datetime.datetime(2024, 5, 30).date(): "30MAY24",
        datetime.datetime(2024, 6, 6).date(): "06JUN24",
        datetime.datetime(2024, 6, 13).date(): "13JUN24",
        datetime.datetime(2024, 6, 20).date(): "20JUN24",
        datetime.datetime(2024, 6, 27).date(): "27JUN24",
    }

    today = datetime.datetime.now().date()

    for date_key, value in nifty_expiry.items():
        if today <= date_key:
            print(value)
            return value


def getBankNiftyExpiryDate():
    banknifty_expiry = {
        datetime.datetime(2023, 11, 15).date(): "15NOV23",
        datetime.datetime(2023, 11, 22).date(): "22NOV23",
        datetime.datetime(2023, 11, 30).date(): "30NOV23",
        datetime.datetime(2023, 12, 6).date(): "06DEC23",
        datetime.datetime(2023, 12, 13).date(): "13DEC23",
        datetime.datetime(2023, 12, 20).date(): "20DEC23",
        datetime.datetime(2023, 12, 28).date(): "08DEC23",
        datetime.datetime(2024, 1, 3).date(): "03JAN24",
        datetime.datetime(2024, 1, 10).date(): "10JAN24",
        datetime.datetime(2024, 1, 17).date(): "17JAN24",
        datetime.datetime(2024, 1, 25).date(): "25JAN24",
        datetime.datetime(2024, 1, 31).date(): "31JAN24",
        datetime.datetime(2024, 2, 7).date(): "07FEB24",
        datetime.datetime(2024, 2, 14).date(): "14FEB24",
        datetime.datetime(2024, 2, 21).date(): "21FEB24",
        datetime.datetime(2024, 2, 29).date(): "29FEB24",
        datetime.datetime(2024, 3, 6).date(): "06MAR24",
        datetime.datetime(2024, 3, 13).date(): "13MAR24",
        datetime.datetime(2024, 3, 20).date(): "20MAR24",
        datetime.datetime(2024, 3, 27).date(): "27MAR24",
        datetime.datetime(2024, 4, 3).date(): "03APR24",
        datetime.datetime(2024, 4, 10).date(): "10APR24",
        datetime.datetime(2024, 4, 16).date(): "16APR24",
        datetime.datetime(2024, 4, 24).date(): "24APR24",
        datetime.datetime(2024, 4, 30).date(): "30APR24",
        datetime.datetime(2024, 5, 8).date(): "08MAY24",
        datetime.datetime(2024, 5, 15).date(): "15MAY24",
        datetime.datetime(2024, 5, 22).date(): "22MAY24",
        datetime.datetime(2024, 5, 29).date(): "29MAY24",
        datetime.datetime(2024, 6, 5).date(): "05JUN24",
        datetime.datetime(2024, 6, 12).date(): "12JUN24",
        datetime.datetime(2024, 6, 19).date(): "19JUN24",
        datetime.datetime(2024, 6, 26).date(): "26JUN24",
    }

    today = datetime.datetime.now().date()

    for date_key, value in banknifty_expiry.items():
        if today <= date_key:
            print(value)
            return value


def getFinNiftyExpiryDate():
    finnifty_expiry = {
        datetime.datetime(2024, 2, 20).date(): "20FEB24",
        datetime.datetime(2024, 2, 27).date(): "27FEB24",
        datetime.datetime(2024, 3, 5).date(): "05MAR24",
        datetime.datetime(2024, 3, 12).date(): "12MAR24",
        datetime.datetime(2024, 3, 19).date(): "19MAR24",
        datetime.datetime(2024, 3, 26).date(): "26MAR24",
        datetime.datetime(2024, 4, 2).date(): "02APR24",
        datetime.datetime(2024, 4, 9).date(): "09APR24",
        datetime.datetime(2024, 4, 16).date(): "16APR24",
        datetime.datetime(2024, 4, 23).date(): "23APR24",
        datetime.datetime(2024, 4, 30).date(): "30APR24",
        datetime.datetime(2024, 5, 7).date(): "07MAY24",
        datetime.datetime(2024, 5, 14).date(): "14MAY24",
        datetime.datetime(2024, 5, 21).date(): "21MAY24",
        datetime.datetime(2024, 5, 28).date(): "28MAY24",
        datetime.datetime(2024, 6, 4).date(): "04JUN24",
        datetime.datetime(2024, 6, 11).date(): "11JUN24",
        datetime.datetime(2024, 6, 18).date(): "18JUN24",
        datetime.datetime(2024, 6, 25).date(): "25JUN24",
    }

    today = datetime.datetime.now().date()

    for date_key, value in finnifty_expiry.items():
        if today <= date_key:
            print(value)
            return value


def getIndexSpot(stock):
    if stock == "BANKNIFTY":
        name = "NSE:BANKNIFTY"
    elif stock == "NIFTY":
        name = "NSE:NIFTY"
    elif stock == "FINNIFTY":
        name = "NSE:FINNIFTY"

    return name


def getOptionFormat(stock, intExpiry, strike, ce_pe):
    return "NFO:" + str(stock) + str(intExpiry) + str(strike) + str(ce_pe)


def getLTP(instrument):
    url = "http://localhost:4000/ltp?instrument=" + instrument
    try:
        resp = requests.get(url)
    except Exception as e:
        print(e)
    data = resp.json()
    return data


def manualLTP(symbol):
    global hist_obj
    exch = symbol[:3]
    sym = symbol[4:]
    tok = get_tokens(symbol)
    ltp = hist_obj.ltpData(exch, symbol, tok)
    time.sleep(1)
    return (ltp['data']['ltp'])


def placeOrder(inst, t_type, qty, order_type, price, variety, papertrading=0):
    global trading_obj
    variety = 'NORMAL'
    exch = inst[:3]
    symbol_name = inst[4:]
    if (order_type == "MARKET"):
        price = 0
    # papertrading = 0 #if this is 1, then real trades will be placed
    token = get_tokens(inst)

    try:
        if (papertrading == 1):
            Targetorderparams = {
                "variety": "NORMAL",
                "tradingsymbol": symbol_name,
                "symboltoken": token,
                "transactiontype": t_type,
                "exchange": exch,
                "ordertype": order_type,
                "producttype": "INTRADAY",  #
                "duration": "DAY",
                "price": price,
                "squareoff": 0,
                "stoploss": 0,
                "triggerprice": 0,
                "trailingStopLoss": 0,
                "quantity": qty
            }

            print(Targetorderparams)
            orderId = trading_obj.placeOrder(Targetorderparams)
            print("The order id is: {}".format(orderId))
            return orderId
        else:
            return 0
    except Exception as e:
        traceback.print_exc()
        print("Order placement failed: {}".format(e.message))


def getHistorical(ticker, interval, duration):
    exch = ticker[:3]
    sym = ticker[4:]
    tok = get_tokens(ticker)

    time_intervals = {
        1: "ONE_MINUTE",
        3: "THREE_MINUTE",
        5: "FIVE_MINUTE",
        10: "TEN_MINUTE",
        15: "FIFTEEN_MINUTE",
        30: "THIRTY_MINUTE",
        60: "ONE_HOUR"
    }

    interval_str = time_intervals.get(interval, "Key not found")
    interval_str = "ONE_MINUTE"

    # find todate
    current_time = datetime.datetime.now()
    previous_minute_time = current_time - timedelta(minutes=1)
    start_date = previous_minute_time - timedelta(days=duration)
    to_date_string = previous_minute_time.strftime("%Y-%m-%d %H:%M")
    start_date_string = start_date.strftime("%Y-%m-%d %H:%M")

    historyparams = {
        "exchange": str(exch),
        #  "tradingsymbol":str(sym),
        "symboltoken": str(tok),
        "interval": interval_str,
        "fromdate": start_date_string,
        "todate": to_date_string
    }
    hist_data = hist_obj.getCandleData(historicDataParams=historyparams)
    hist_data = pd.DataFrame(hist_data['data'])
    hist_data.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
    hist_data['datetime2'] = hist_data['timestamp'].copy()
    hist_data['timestamp'] = pd.to_datetime(hist_data['timestamp'])
    hist_data.set_index('timestamp', inplace=True)
    # finaltimeframe = str(interval)  + "min"
    if interval < 375:
        finaltimeframe = str(interval) + "min"
    elif interval == 375:
        finaltimeframe = "D"

    # Resample to a specific time frame, for example, 30 minutes
    resampled_df = hist_data.resample(finaltimeframe).agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum',
        'datetime2': 'first'
    })

    # If you want to fill any missing values with a specific method, you can use fillna
    # resampled_df = resampled_df.fillna(method='ffill')  # Forward fill

    resampled_df = resampled_df.dropna(subset=['open'])
    return (resampled_df)


total_stocks_read_in_sec = 0

"""def getHistorical_old(ticker, interval, duration):
    exch = ticker[:3]
    sym = ticker[4:]
    tok = get_tokens(ticker) if "-EQ" in ticker else sym

    time_intervals = {
        1: "ONE_MINUTE",
        3: "THREE_MINUTE",
        5: "FIVE_MINUTE",
        10: "TEN_MINUTE",
        15: "FIFTEEN_MINUTE",
        30: "THIRTY_MINUTE",
        60: "ONE_HOUR",
        1440: "ONE_DAY"
    }

    interval_str = time_intervals.get(interval, "Key not found")

    # find todate
    current_time = datetime.datetime.now()
    previous_minute_time = current_time - timedelta(minutes=1)
    start_date = previous_minute_time - timedelta(days=duration)
    to_date_string = previous_minute_time.strftime("%Y-%m-%d %H:%M")
    start_date_string = start_date.strftime("%Y-%m-%d %H:%M")

    ## Deepak Modified
    if tok == None:
        print("----------------- Missing Token Found -----------------------", ticker)
        tok = 881

    historyparams = {
        "exchange": str(exch),
        #  "tradingsymbol":str(sym),
        "symboltoken": str(tok),
        "interval": interval_str,
        "fromdate": start_date_string,
        "todate": to_date_string
    }

    try:
        hist_data = get_candle_data_with_retry(hist_obj, historyparams, sym)
        hist_data = pd.DataFrame(hist_data['data'])
        hist_data.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
    except Exception as e:
        print(f"Error: {e}")
    return (hist_data)
"""


def getHistorical_old(ticker, interval, duration,attempt=0 ,retries=3, delay=10):
    global hist_obj

    # DEBUG - print object identity
    print(f"DEBUG hist_obj id: {id(hist_obj)}")
    print(f"DEBUG hist_obj type: {type(hist_obj)}")
    print(f"DEBUG hist_obj is None: {hist_obj is None}")
    try:
        print(f"DEBUG hist_obj token: {hist_obj.access_token[:20] if hist_obj.access_token else 'NO TOKEN'}")
    except Exception as e:
        print(f"DEBUG token check failed: {e}")

    # Re-login if token expired mid-session
    if hist_obj is None:
        print("hist_obj missing — re-logging in...")
        login_historical()

    exch = ticker[:3]
    sym = ticker[4:]
    tok = get_tokens(ticker) if "-EQ" in ticker else sym

    # Convert interval to int if it's a string
    if isinstance(interval, str):
        interval = int(interval)

    time_intervals = {
        1: "ONE_MINUTE",
        3: "THREE_MINUTE",
        5: "FIVE_MINUTE",
        10: "TEN_MINUTE",
        15: "FIFTEEN_MINUTE",
        30: "THIRTY_MINUTE",
        60: "ONE_HOUR",
        1440: "ONE_DAY",
        7200: "ONE_WEEK"
    }

    interval_str = time_intervals.get(interval, "Key not found")

    # find todate
    current_time = datetime.datetime.now()
    previous_minute_time = current_time - timedelta(minutes=1)
    start_date = previous_minute_time - timedelta(days=duration)
    to_date_string = previous_minute_time.strftime("%Y-%m-%d %H:%M")
    start_date_string = start_date.strftime("%Y-%m-%d %H:%M")

    ## Deepak Modified - Handle missing token
    if tok == None:
        print(f"❌ ERROR: Missing token for {ticker}")
        print(f"   Cannot fetch historical data without valid token")
        print(f"   This ticker will be skipped")
        return pd.DataFrame()  # Return empty DataFrame instead of using fallback token
    
    print(f"📊 Fetching historical data for {ticker}")
    print(f"   Token: {tok}, Exchange: {exch}, Interval: {interval_str}")
    print(f"   Date range: {start_date_string} to {to_date_string}")

    historyparams = {
        "exchange": str(exch),
        #  "tradingsymbol":str(sym),
        "symboltoken": str(tok),
        "interval": interval_str if interval_str != 'ONE_WEEK' else 'ONE_DAY',
        "fromdate": start_date_string,
        "todate": to_date_string
    }

    while attempt < retries:
        try:
            hist_data = get_candle_data_with_retry(hist_obj, historyparams, sym)
            hist_data = pd.DataFrame(hist_data['data'])
            hist_data.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
            # If you want to fill any missing values with a specific method, you can use fillna
            # resampled_df = resampled_df.fillna(method='ffill')  # Forward fill
            #hist_data['datetime2'] = hist_data['timestamp'].copy()
            #hist_data['timestamp'] = pd.to_datetime(hist_data['timestamp'])
            #hist_data.set_index('timestamp', inplace=True)
            # finaltimeframe = str(interval)  + "min"
            if interval == 7200:
                hist_data['datetime2'] = hist_data['timestamp'].copy()
                hist_data['timestamp'] = pd.to_datetime(hist_data['timestamp'])
                finaltimeframe = str(interval) + "min"
                hist_data.set_index('timestamp', inplace=True)
                resampled_df = hist_data.resample(finaltimeframe).agg({
                    'open': 'first',
                    'high': 'max',
                    'low': 'min',
                    'close': 'last',
                    'volume': 'sum',
                    'datetime2': 'first'
                })
                hist_data = resampled_df.dropna(subset=['open'])
            return (hist_data)
        except Exception as e:
            print(f"❌ Attempt {attempt + 1}/{retries} failed for {ticker}: {e}")
            print(f"   Error type: {type(e).__name__}")
            print(f"   Token used: {tok}, Exchange: {exch}")
            attempt += 1
            if attempt < retries:
                print(f"   Retrying in {delay} seconds...")
                time.sleep(delay)
                return getHistorical_old(ticker, interval, duration, attempt, retries, 10)
            print(f"❌ FINAL FAILURE: Could not fetch data for {ticker} after {retries} retries")
            return pd.DataFrame()  # Return empty DataFrame on final failure
    ##raise Exception("Failed to get candle data after multiple retries")


def get_candle_data_with_retry(hist_obj, historyparams, sym, retries=3, delay=10):
    attempt = 0
    while attempt < retries:
        try:
            print(f"📡 API call for {sym} (attempt {attempt + 1}/{retries})")
            candle_data = hist_obj.getCandleData(historicDataParams=historyparams)
            time.sleep(1 / 3)
            
            # Validate response
            if candle_data and 'data' in candle_data:
                print(f"✅ Received {len(candle_data['data'])} candles for {sym}")
                return candle_data
            else:
                print(f"⚠️ Empty or invalid response for {sym}: {candle_data}")
                raise Exception("Empty or invalid API response")
                
        except Exception as e:
            print(f"❌ API call attempt {attempt + 1}/{retries} failed for {sym}: {e}")
            print(f"   Parameters: exchange={historyparams.get('exchange')}, token={historyparams.get('symboltoken')}")
            attempt += 1
            if attempt < retries:
                print(f"   Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                print(f"❌ All {retries} attempts failed for {sym}")
                raise Exception(f"Failed to get candle data for {sym} after {retries} retries")

# Example usag
