import pyotp
import json
import datetime
from datetime import timedelta
from SmartApi import SmartConnect

# --- Credentials ---
API_KEY = 'zbamtCJi'
CLIENT_CODE = 'M98891'
PASSWORD = '8086'
TOTP_SECRET = 'YDVEL5XNUK3PYLVRM7U2ZVFNSQ'
REGISTERED_IP = "167.103.120.85"

def main():
    print("--- Angel One Independent Connection Test ---")
    
    # 1. Initialize SmartConnect
    print(f"Initializing SmartConnect with API Key: {API_KEY}")
    obj = SmartConnect(api_key=API_KEY)
    
    # Apply IP Overrides
    obj.clientPublicIp = REGISTERED_IP
    obj.clientLocalIp = REGISTERED_IP
    
    clean_otp = TOTP_SECRET.replace(" ", "").strip()
    totp = pyotp.TOTP(clean_otp).now()
    
    print("Attempting to generate session...")
    try:
        session = obj.generateSession(CLIENT_CODE, PASSWORD, totp)
        
        if session.get('status'):
            jwt_token = session['data']['jwtToken']
            obj.setAccessToken(jwt_token)
            print("=> Login Successful!")
            print(f"JWT Token starts with: {jwt_token[:15]}...")
        else:
            print(f"=> Login Failed: {session.get('message')}")
            return
            
    except Exception as e:
        print(f"Exception during login: {e}")
        return

    # --- Fetch Current Data (LTP) ---
    print("\n--- Fetching Current LTP Data ---")
    exchange = "NSE"
    symbol = "RELIANCE-EQ"
    token = "2885"  # Valid token for Reliance
    
    try:
        ltp_resp = obj.ltpData(exchange, symbol, token)
        if isinstance(ltp_resp, dict) and ltp_resp.get('status'):
            print(f"SUCCESS fetching LTP for {symbol}:")
            print(json.dumps(ltp_resp['data'], indent=2))
        else:
            msg = ltp_resp.get('message') if isinstance(ltp_resp, dict) else "Unknown Response"
            code = ltp_resp.get('errorCode') if isinstance(ltp_resp, dict) else "N/A"
            print(f"FAILED to fetch LTP: {msg} / Error Code: {code}")
            if isinstance(ltp_resp, dict) and not ltp_resp.get('status'):
                print(f"Full Response: {ltp_resp}")
    except Exception as e:
        print(f"Exception during LTP fetch: {e}")

    # --- Fetch Historical Data ---
    print("\n--- Fetching Historical Candle Data ---")
    
    current_time = datetime.datetime.now()
    start_date = current_time - timedelta(days=30)
    
    to_date_string = current_time.strftime("%Y-%m-%d %H:%M")
    start_date_string = start_date.strftime("%Y-%m-%d %H:%M")
    
    historyparams = {
        "exchange": exchange,
        "symboltoken": token,
        "interval": "ONE_DAY",
        "fromdate": start_date_string,
        "todate": to_date_string
    }
    
    print(f"History Params: {historyparams}")
    try:
        hist_resp = obj.getCandleData(historicDataParams=historyparams)
        if isinstance(hist_resp, dict) and hist_resp.get('status'):
            data_points = len(hist_resp.get('data', []))
            print(f"SUCCESS fetching historical data: Got {data_points} candles.")
            if data_points > 0:
                print("Latest candle ([timestamp, open, high, low, close, volume]):")
                print(hist_resp['data'][-1])
        else:
            msg = hist_resp.get('message') if isinstance(hist_resp, dict) else "Unknown Response"
            code = hist_resp.get('errorCode') if isinstance(hist_resp, dict) else "N/A"
            print(f"FAILED to fetch History: {msg} / Error Code: {code}")
            if isinstance(hist_resp, dict) and not hist_resp.get('status'):
                 print(f"Full Response: {hist_resp}")
    except Exception as e:
        print(f"Exception during History fetch: {e}")
        
if __name__ == "__main__":
    main()
