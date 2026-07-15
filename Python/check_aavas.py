import helper_angel
import json

tokens_map = helper_angel.get_multiple_tokens(["NSE:AAVAS-EQ"])
token = tokens_map.get("NSE:AAVAS-EQ")

if not hasattr(helper_angel, 'hist_obj') or helper_angel.hist_obj is None:
    helper_angel.login_historical()

req = {"NSE": [token]}
resp = helper_angel.hist_obj.getMarketData("FULL", req)

if resp and 'data' in resp and 'fetched' in resp['data']:
    item = resp['data']['fetched'][0]
    print(f"Date: {item.get('exchFeedTime')}")
    print(f"Open: {item.get('open')}")
    print(f"High: {item.get('high')}")
    print(f"Low: {item.get('low')}")
    print(f"Close (LTP): {item.get('ltp')}")
    print(f"Volume: {item.get('tradeVolume')}")
else:
    print("Could not fetch data:", resp)
