import pandas as pd
import helper_angel
import time

tickers = ['NSE:SBIN-EQ', 'NSE:TCS-EQ', 'NSE:RELIANCE-EQ']

start = time.time()
for t in tickers:
    print(t, helper_angel.get_tokens(t))
print("Old logic:", time.time() - start)

def get_multiple_tokens(symbols_list):
    res = {}
    for sym in symbols_list:
        exch = sym[:3]
        s = sym[4:]
        if s == "NIFTY": res[sym] = "99926000"
        elif s == "BANKNIFTY": res[sym] = "99926009"
        elif s == "FINNIFTY": res[sym] = "99926037"
    
    df = helper_angel.allinst
    if not hasattr(helper_angel, '_token_map'):
        helper_angel._token_map = dict(zip(df['exch_seg'] + ":" + df['symbol'], df['token']))
        
    for sym in symbols_list:
        if sym not in res:
            res[sym] = str(helper_angel._token_map.get(sym, ""))
            
    return res

start = time.time()
print(get_multiple_tokens(tickers))
print("New logic:", time.time() - start)
