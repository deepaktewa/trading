import trading_recommendations as tr
scrips = tr.read_scrips_from_sheet("Sheet3.1 5Apr")
if scrips:
    tr.update_prices_full_mode_cache(scrips)
