from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/archive"
KEYS = {
    "product": ["product_id"],
    "hh_demographic": ["household_key"],
    "campaign_desc": ["campaign"],
    "campaign_table": ["campaign", "household_key"],
    "coupon": ["campaign", "coupon_upc", "product_id"],
    "coupon_redempt": ["campaign", "coupon_upc", "household_key", "day"],
    "transaction_data": ["basket_id", "product_id"],
    "causal_data": ["product_id", "store_id", "week_no"],
}


def read_table(name, folder=RAW, chunksize=None):
    path = folder / f"{name}.csv"
    names = pd.read_csv(path, nrows=0).columns.str.lower()
    return pd.read_csv(path, header=0, names=names, chunksize=chunksize,
                       dtype={"display": "string", "mailer": "string"},
                       keep_default_na=False, na_values=["", " "])


def profile(name, frame):
    counts = frame.isna().sum().to_dict()
    counts.update(rows=len(frame), repeats=frame.duplicated().sum(),
                  repeated_keys=frame.duplicated(KEYS[name]).sum())
    return counts


def product_blocks(chunks):
    """Keep each product together so duplicates across chunk boundaries count."""
    tail = None
    for chunk in chunks:
        block = pd.concat([tail, chunk], ignore_index=True)
        ids = block.product_id
        if not ids.is_monotonic_increasing:
            raise ValueError("Expected causal_data sorted by product_id")
        split = ids.searchsorted(ids.iloc[-1])
        yield block.iloc[:split]
        tail = block.iloc[split:].copy()
    if tail is not None:
        yield tail


def causal_profile(products, stores):
    from collections import Counter
    totals = Counter()
    for block in product_blocks(read_table("causal_data", chunksize=500_000)):
        totals.update(profile("causal_data", block))
        totals["unknown_products"] += (~block.product_id.isin(products)).sum()
        totals["unseen_stores"] += (~block.store_id.isin(stores)).sum()
    return totals
