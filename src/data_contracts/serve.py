"""Inference-side helpers: validate one batch end-to-end and update the SLA log."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from . import models as M
from .features import Contract, default_contracts, load_contracts

SLA_LOG_PATH = Path(__file__).resolve().parents[2] / "models" / "sla_log.parquet"


def _get_contracts() -> dict[str, Contract]:
    contracts = load_contracts()
    if not contracts:
        contracts = default_contracts()
    return contracts


def validate_batch(
    table: str,
    df: pd.DataFrame,
    reference: pd.DataFrame | None = None,
) -> dict[str, Any]:
    contracts = _get_contracts()
    if table not in contracts:
        raise KeyError(f"unknown table {table!r}; known: {sorted(contracts)}")
    contract = contracts[table]
    results = M.run_contract(df, contract)
    summary = M.summarise_results(results)
    sla = M.detect_sla_breach(df, contract)
    drift = M.quantify_drift(reference, df, contract) if reference is not None else {}

    pass_overall = (
        summary["compliance_pct"] >= 99.0
        and sla["freshness_ok"]
        and sla["completeness_ok"]
    )
    record = dict(
        table=table,
        producer_team=contract.producer_team,
        contract_version=contract.version,
        pass_=pass_overall,
        compliance_pct=summary["compliance_pct"],
        violations=summary["violations"],
        sla_breach=(not sla["freshness_ok"]) or (not sla["completeness_ok"]),
        sla=sla,
        drift_summary=drift,
        ts=datetime.utcnow().isoformat(),
    )
    _append_sla_log(record)
    return record


def _append_sla_log(record: dict[str, Any]) -> None:
    SLA_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    row = dict(
        ts=record["ts"],
        table=record["table"],
        producer_team=record["producer_team"],
        compliance_pct=record["compliance_pct"],
        sla_breach=record["sla_breach"],
        n_violations=len(record["violations"]),
    )
    df_new = pd.DataFrame([row])
    if SLA_LOG_PATH.exists():
        old = pd.read_parquet(SLA_LOG_PATH)
        df_new = pd.concat([old, df_new], ignore_index=True)
    df_new.to_parquet(SLA_LOG_PATH, index=False)


def sla_dashboard() -> dict[str, Any]:
    if not SLA_LOG_PATH.exists():
        return dict(contract_compliance_pct=100.0, breach_history=[])
    log = pd.read_parquet(SLA_LOG_PATH)
    if log.empty:
        return dict(contract_compliance_pct=100.0, breach_history=[])
    overall = float(log["compliance_pct"].mean())
    breaches = log[log["sla_breach"]].tail(50).to_dict(orient="records")
    return dict(contract_compliance_pct=round(overall, 2), breach_history=breaches)
