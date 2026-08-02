"""
screener_filters.py – Build a flat, filterable dataset across all stocks
combining the computed screening parameters (parameters.py) and the raw
ratios stored per stock, for the Filter/Export screen in app.py.
"""

from __future__ import annotations

import pandas as pd

import parameters as prm
import storage

PARAM_PREFIX = "param: "
RATIO_PREFIX = "ratio: "


def collect_ratio_field_names(all_stocks: list[dict]) -> list[str]:
    """Union of all ratio keys seen across every stock's latest ratios."""
    names: set[str] = set()
    for stock in all_stocks:
        ratios = storage.get_latest_ratios(stock["company_id"])
        names.update(ratios.keys())
    return sorted(names)


def get_filter_fields(all_stocks: list[dict]) -> dict[str, list[str]]:
    """Return {"Parameters": [...], "Ratios": [...]} of selectable field labels."""
    return {
        "Parameters": [f"{PARAM_PREFIX}{n}" for n in prm.PARAMETER_NAMES],
        "Ratios": [f"{RATIO_PREFIX}{n}" for n in collect_ratio_field_names(all_stocks)],
    }


def build_dataset(all_stocks: list[dict]) -> pd.DataFrame:
    """
    One row per stock: symbol, name, sector, industry, then one column per
    parameter (raw numeric value) and one column per ratio (raw numeric value).
    """
    records = []
    for stock in all_stocks:
        cid = stock["company_id"]
        rec = {
            "symbol": stock["symbol"],
            "name": stock.get("name", ""),
            "sector": stock.get("sector", ""),
            "industry": stock.get("industry", ""),
        }

        for p in prm.compute_parameters(cid):
            rec[f"{PARAM_PREFIX}{p['name']}"] = p["raw"]

        ratios = storage.get_latest_ratios(cid)
        for k, v in ratios.items():
            rec[f"{RATIO_PREFIX}{k}"] = prm.to_numeric(v)

        records.append(rec)

    return pd.DataFrame(records)


def apply_filters(df: pd.DataFrame, filters: dict[str, tuple[float | None, float | None]]) -> pd.DataFrame:
    """
    filters: {column_name: (min_value_or_None, max_value_or_None)}
    A stock passes a filter if its value is missing (not enough data) OR
    falls within [min, max] (either bound may be None = unbounded).
    """
    mask = pd.Series(True, index=df.index)
    for col, (lo, hi) in filters.items():
        if col not in df.columns:
            continue
        col_vals = df[col]
        in_range = pd.Series(True, index=df.index)
        if lo is not None:
            in_range = in_range & (col_vals >= lo)
        if hi is not None:
            in_range = in_range & (col_vals <= hi)
        col_mask = col_vals.isna() | in_range  # missing data never excludes a row
        mask = mask & col_mask
    return df[mask]
