"""Synthetic data generator for five source tables with injected drift events.

Run as:
    python -m data_contracts.data

Writes parquet files under data/processed/. Each table contains a `_drift_flag`
column used as ground truth in evaluation.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
RAW = DATA_DIR / "raw"
PROCESSED = DATA_DIR / "processed"

SEED = 42

COUNTRIES = ["AE", "SA", "EG", "PK", "IN", "GB", "US", "DE", "FR", "JP"]
TIERS_REF = ["bronze", "silver", "gold"]
TIERS_DRIFT = TIERS_REF + ["platinum", "diamond"]
CURRENCIES_REF = ["USD"]
CURRENCIES_DRIFT = ["USD", "AED", "EUR"]
ORDER_STATUS = ["created", "paid", "shipped", "cancelled"]
PRODUCT_CATS_REF = ["apparel", "electronics", "home", "beauty", "sports"]
PRODUCT_CATS_DRIFT = ["electronics", "home", "beauty", "sports", "automotive"]
PAYMENT_GATEWAYS = ["stripe", "paypal", "adyen", "tabby"]
PAYMENT_STATUS = ["pending", "succeeded", "failed", "refunded"]


def _gen_customers(n: int = 25_000, drift_at: float = 0.7) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    cut = int(n * drift_at)
    customer_id = np.arange(1, n + 1)
    signup_date = pd.to_datetime("2023-01-01") + pd.to_timedelta(
        rng.integers(0, 720, size=n), unit="D"
    )
    country = rng.choice(COUNTRIES, size=n, p=np.array([0.18, 0.05, 0.04, 0.10, 0.18, 0.10, 0.20, 0.05, 0.05, 0.05]))
    tier_pre = rng.choice(TIERS_REF, size=cut, p=[0.55, 0.30, 0.15])
    tier_post = rng.choice(TIERS_DRIFT, size=n - cut, p=[0.40, 0.25, 0.15, 0.12, 0.08])
    tier = np.concatenate([tier_pre, tier_post])
    lifetime_value = np.clip(rng.lognormal(mean=5.5, sigma=0.7, size=n), 0, None).round(2)
    email_hash = [f"h{rng.integers(10**9, 10**10):010d}" for _ in range(n)]
    drift_flag = np.zeros(n, dtype=bool)
    drift_flag[cut:] = np.isin(tier_post, ["platinum", "diamond"])
    return pd.DataFrame(
        dict(
            customer_id=customer_id,
            signup_date=signup_date,
            country=country,
            tier=tier,
            lifetime_value=lifetime_value,
            email_hash=email_hash,
            _drift_flag=drift_flag,
        )
    )


def _gen_orders(n: int = 30_000, drift_at: float = 0.7) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 1)
    cut = int(n * drift_at)
    order_id = np.arange(1, n + 1)
    customer_id = rng.integers(1, 25_001, size=n)
    ts = pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 240 * 24 * 60, size=n), unit="m")
    amount = np.clip(rng.gamma(shape=2.0, scale=40.0, size=n), 0, None).round(2)
    cur_pre = rng.choice(CURRENCIES_REF, size=cut)
    cur_post = rng.choice(CURRENCIES_DRIFT, size=n - cut, p=[0.55, 0.30, 0.15])
    currency = np.concatenate([cur_pre, cur_post])
    status = rng.choice(ORDER_STATUS, size=n, p=[0.10, 0.55, 0.30, 0.05])
    drift_flag = np.zeros(n, dtype=bool)
    drift_flag[cut:] = np.isin(cur_post, ["AED", "EUR"])
    return pd.DataFrame(
        dict(
            order_id=order_id,
            customer_id=customer_id,
            ts=ts,
            amount=amount,
            currency=currency,
            status=status,
            _drift_flag=drift_flag,
        )
    )


def _gen_products(n: int = 12_000, drift_at: float = 0.7) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 2)
    cut = int(n * drift_at)
    sku = [f"SKU-{i:06d}" for i in range(1, n + 1)]
    cat_pre = rng.choice(PRODUCT_CATS_REF, size=cut)
    cat_post = rng.choice(PRODUCT_CATS_DRIFT, size=n - cut)
    category = np.concatenate([cat_pre, cat_post])
    price = np.clip(rng.gamma(2.5, 30.0, size=n), 0, None).round(2)
    weight_g = np.clip(rng.gamma(2.0, 200.0, size=n), 0, None).round(1)
    drift_flag = np.zeros(n, dtype=bool)
    drift_flag[cut:] = (cat_post == "automotive") | ~np.isin(cat_post, PRODUCT_CATS_REF)
    return pd.DataFrame(
        dict(
            sku=sku,
            category=category,
            price=price,
            weight_g=weight_g,
            _drift_flag=drift_flag,
        )
    )


def _gen_events(n: int = 25_000, drift_frac: float = 0.03) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 3)
    event_id = np.arange(1, n + 1)
    ts = pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 240 * 24 * 60, size=n), unit="m")
    user_id = rng.integers(1, 25_001, size=n)
    base_names = ["page_view", "add_to_cart", "checkout", "search", "click", "scroll"]
    event_name = rng.choice(base_names, size=n, p=[0.45, 0.10, 0.05, 0.15, 0.20, 0.05]).astype(object)
    drift_idx = rng.choice(n, size=int(n * drift_frac), replace=False)
    # Inject names that violate ^[a-z_]+$
    bad_names = ["Page View!", "ADD-TO-CART", "checkout 2", "@search"]
    for i, idx in enumerate(drift_idx):
        event_name[idx] = bad_names[i % len(bad_names)]
    props_json = ['{"k":"v"}'] * n
    drift_flag = np.zeros(n, dtype=bool)
    drift_flag[drift_idx] = True
    return pd.DataFrame(
        dict(
            event_id=event_id,
            ts=ts,
            user_id=user_id,
            event_name=event_name,
            props_json=props_json,
            _drift_flag=drift_flag,
        )
    )


def _gen_payments(n: int = 15_000, drift_at: float = 0.8, null_spike: float = 0.05) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 4)
    cut = int(n * drift_at)
    payment_id = np.arange(1, n + 1)
    order_id = rng.integers(1, 30_001, size=n)
    ts = pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 240 * 24 * 60, size=n), unit="m")
    amount = np.clip(rng.gamma(2.2, 35.0, size=n), 0, None).round(2)
    gateway = rng.choice(PAYMENT_GATEWAYS, size=n, p=[0.45, 0.20, 0.20, 0.15]).astype(object)
    # Inject nulls in the post-cut region above the contracted threshold
    post_idx = np.arange(cut, n)
    spike_n = int(len(post_idx) * null_spike)
    null_idx = rng.choice(post_idx, size=spike_n, replace=False)
    gateway[null_idx] = None
    status = rng.choice(PAYMENT_STATUS, size=n, p=[0.05, 0.85, 0.07, 0.03])
    drift_flag = np.zeros(n, dtype=bool)
    drift_flag[null_idx] = True
    return pd.DataFrame(
        dict(
            payment_id=payment_id,
            order_id=order_id,
            ts=ts,
            amount=amount,
            gateway=gateway,
            status=status,
            _drift_flag=drift_flag,
        )
    )


def generate_all() -> dict[str, pd.DataFrame]:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    tables = dict(
        customers=_gen_customers(),
        orders=_gen_orders(),
        products=_gen_products(),
        events=_gen_events(),
        payments=_gen_payments(),
    )
    for name, df in tables.items():
        out = PROCESSED / f"{name}.parquet"
        df.to_parquet(out, index=False)
    return tables


if __name__ == "__main__":
    tables = generate_all()
    total = sum(len(v) for v in tables.values())
    print(f"wrote {len(tables)} tables, {total:,} total rows -> data/processed/")
    for name, df in tables.items():
        print(f"  {name:>10s}  rows={len(df):>7,d}  drift_rows={int(df['_drift_flag'].sum()):>5,d}")
