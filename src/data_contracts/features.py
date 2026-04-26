"""Contract definitions and a pandera-style schema model.

A `Contract` is a JSON-serializable description of expectations for one table.
Each `Column` describes dtype, nullability, range, regex, allowed-set, etc.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import json

CONTRACTS_DIR = Path(__file__).resolve().parents[2] / "models" / "contracts"


@dataclass
class Column:
    name: str
    dtype: str  # "int", "float", "str", "datetime", "bool"
    nullable: bool = False
    nullable_pct_max: float = 0.0  # max share of nulls allowed even when nullable
    range: tuple[float, float] | None = None
    regex: str | None = None
    allowed: list[str] | None = None


@dataclass
class Contract:
    table: str
    version: int
    producer_team: str
    freshness_minutes: int
    min_rows: int
    max_rows: int
    columns: list[Column] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Contract":
        cols = [Column(**c) for c in d["columns"]]
        d2 = {k: v for k, v in d.items() if k != "columns"}
        return cls(columns=cols, **d2)


def default_contracts() -> dict[str, Contract]:
    """Return one Contract per table, matching the synthetic data generator."""
    customers = Contract(
        table="customers",
        version=1,
        producer_team="growth-eng",
        freshness_minutes=60,
        min_rows=10_000,
        max_rows=200_000,
        columns=[
            Column("customer_id", "int", nullable=False),
            Column("signup_date", "datetime", nullable=False),
            Column("country", "str", nullable=False, regex=r"^[A-Z]{2}$"),
            Column("tier", "str", nullable=False, allowed=["bronze", "silver", "gold"]),
            Column("lifetime_value", "float", nullable=False, range=(0.0, 100_000.0)),
            Column("email_hash", "str", nullable=False, regex=r"^h\d{10}$"),
        ],
    )
    orders = Contract(
        table="orders",
        version=1,
        producer_team="commerce-eng",
        freshness_minutes=15,
        min_rows=20_000,
        max_rows=500_000,
        columns=[
            Column("order_id", "int", nullable=False),
            Column("customer_id", "int", nullable=False),
            Column("ts", "datetime", nullable=False),
            Column("amount", "float", nullable=False, range=(0.0, 100_000.0)),
            Column("currency", "str", nullable=False, allowed=["USD"]),
            Column("status", "str", nullable=False, allowed=["created", "paid", "shipped", "cancelled"]),
        ],
    )
    products = Contract(
        table="products",
        version=1,
        producer_team="catalog-eng",
        freshness_minutes=240,
        min_rows=5_000,
        max_rows=100_000,
        columns=[
            Column("sku", "str", nullable=False, regex=r"^SKU-\d{6}$"),
            Column("category", "str", nullable=False, allowed=["apparel", "electronics", "home", "beauty", "sports"]),
            Column("price", "float", nullable=False, range=(0.0, 50_000.0)),
            Column("weight_g", "float", nullable=False, range=(0.0, 100_000.0)),
        ],
    )
    events = Contract(
        table="events",
        version=1,
        producer_team="product-analytics",
        freshness_minutes=10,
        min_rows=10_000,
        max_rows=10_000_000,
        columns=[
            Column("event_id", "int", nullable=False),
            Column("ts", "datetime", nullable=False),
            Column("user_id", "int", nullable=False),
            Column("event_name", "str", nullable=False, regex=r"^[a-z_]+$"),
            Column("props_json", "str", nullable=False),
        ],
    )
    payments = Contract(
        table="payments",
        version=1,
        producer_team="payments-eng",
        freshness_minutes=15,
        min_rows=5_000,
        max_rows=500_000,
        columns=[
            Column("payment_id", "int", nullable=False),
            Column("order_id", "int", nullable=False),
            Column("ts", "datetime", nullable=False),
            Column("amount", "float", nullable=False, range=(0.0, 100_000.0)),
            Column("gateway", "str", nullable=True, nullable_pct_max=0.01,
                   allowed=["stripe", "paypal", "adyen", "tabby"]),
            Column("status", "str", nullable=False, allowed=["pending", "succeeded", "failed", "refunded"]),
        ],
    )
    return dict(
        customers=customers, orders=orders, products=products,
        events=events, payments=payments,
    )


def save_contracts(contracts: dict[str, Contract]) -> Path:
    CONTRACTS_DIR.mkdir(parents=True, exist_ok=True)
    for c in contracts.values():
        path = CONTRACTS_DIR / f"{c.table}__v{c.version}.json"
        path.write_text(json.dumps(c.to_dict(), default=str, indent=2))
    return CONTRACTS_DIR


def load_contracts() -> dict[str, Contract]:
    out: dict[str, Contract] = {}
    if not CONTRACTS_DIR.exists():
        return out
    for path in CONTRACTS_DIR.glob("*.json"):
        d = json.loads(path.read_text())
        c = Contract.from_dict(d)
        out[c.table] = c
    return out
