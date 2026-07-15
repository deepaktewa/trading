import helper_angel
import json
tokens = {"NSE": ["3045"]}
if not hasattr(helper_angel, 'hist_obj') or helper_angel.hist_obj is None: helper_angel.login_historical()
resp = helper_angel.hist_obj.getMarketData("FULL", tokens)
print(json.dumps(resp['data']['fetched'][0], indent=2))
