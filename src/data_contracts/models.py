"""Expectation runner, drift quantifier, SLA detector.

This module is intentionally lightweight so the notebooks run without Great
Expectations being installed. The runner exposes the same surface area
(`expect_column_*`) so a drop-in to GE is trivial.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from .features import Column, Contract

MODEL_DIR = Path(__file__).resolve().parents[2] / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)


# ---------- Expectation runner ----------

@dataclass
class ExpectationResult:
    column: str
    expectation: str
    success: bool
    observed: Any
    sample_failures: list[Any]


def _check_dtype(series: pd.Series, expected: str) -> bool:
    s = series
    if expected == "int":
        return pd.api.types.is_integer_dtype(s)
    if expected == "float":
        return pd.api.types.is_float_dtype(s) or pd.api.types.is_integer_dtype(s)
    if expected == "str":
        return pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s)
    if expected == "datetime":
        return pd.api.types.is_datetime64_any_dtype(s)
    if expected == "bool":
        return pd.api.types.is_bool_dtype(s)
    return False


def run_column_expectations(df: pd.DataFrame, col: Column) -> list[ExpectationResult]:
    out: list[ExpectationResult] = []

    if col.name not in df.columns:
        out.append(ExpectationResult(col.name, "expect_column_to_exist", False, None, []))
        return out
    out.append(ExpectationResult(col.name, "expect_column_to_exist", True, True, []))

    s = df[col.name]
    out.append(ExpectationResult(
        col.name, "expect_column_values_to_be_of_type",
        _check_dtype(s, col.dtype), str(s.dtype), [],
    ))

    null_pct = float(s.isna().mean())
    null_ok = (col.nullable and null_pct <= col.nullable_pct_max) or (not col.nullable and null_pct == 0)
    out.append(ExpectationResult(
        col.name, "expect_column_values_to_not_be_null",
        null_ok, null_pct,
        s[s.isna()].head(5).tolist(),
    ))

    if col.range is not None and pd.api.types.is_numeric_dtype(s):
        lo, hi = col.range
        bad = s[(s < lo) | (s > hi)].dropna()
        out.append(ExpectationResult(
            col.name, "expect_column_values_to_be_between",
            bool(bad.empty), [float(s.min()), float(s.max())], bad.head(5).tolist(),
        ))

    if col.regex is not None:
        pattern = re.compile(col.regex)
        non_null = s.dropna().astype(str)
        bad = non_null[~non_null.map(lambda x: bool(pattern.match(x)))]
        out.append(ExpectationResult(
            col.name, "expect_column_values_to_match_regex",
            bool(bad.empty), col.regex, bad.head(5).tolist(),
        ))

    if col.allowed is not None:
        non_null = s.dropna()
        bad = non_null[~non_null.isin(col.allowed)]
        out.append(ExpectationResult(
            col.name, "expect_column_values_to_be_in_set",
            bool(bad.empty), col.allowed, bad.unique()[:5].tolist(),
        ))
    return out


def run_contract(df: pd.DataFrame, contract: Contract) -> list[ExpectationResult]:
    results: list[ExpectationResult] = []
    for col in contract.columns:
        results.extend(run_column_expectations(df, col))
    return results


# ---------- Drift quantification ----------

def psi(reference: np.ndarray, current: np.ndarray, bins: int = 10, eps: float = 1e-6) -> float:
    """Population Stability Index for a numeric column."""
    ref = np.asarray(reference, dtype=float)
    cur = np.asarray(current, dtype=float)
    if len(ref) == 0 or len(cur) == 0:
        return 0.0
    edges = np.quantile(ref, np.linspace(0, 1, bins + 1))
    edges = np.unique(edges)
    if len(edges) < 3:
        return 0.0
    p, _ = np.histogram(ref, bins=edges)
    q, _ = np.histogram(cur, bins=edges)
    p = p / max(p.sum(), 1)
    q = q / max(q.sum(), 1)
    p = np.maximum(p, eps)
    q = np.maximum(q, eps)
    return float(np.sum((p - q) * np.log(p / q)))


def chi_square_drift(reference: pd.Series, current: pd.Series) -> tuple[float, float]:
    """Chi-square drift test for a categorical column. Returns (chi2, p_value)."""
    cats = sorted(set(reference.dropna().unique()) | set(current.dropna().unique()))
    o = current.value_counts().reindex(cats, fill_value=0).to_numpy(dtype=float)
    e = reference.value_counts().reindex(cats, fill_value=0).to_numpy(dtype=float)
    e = np.maximum(e, 1.0) * (o.sum() / max(e.sum(), 1.0))
    chi2 = float(np.sum((o - e) ** 2 / e))
    df = max(len(cats) - 1, 1)
    p_val = float(1 - stats.chi2.cdf(chi2, df))
    return chi2, p_val


def quantify_drift(reference: pd.DataFrame, current: pd.DataFrame, contract: Contract) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for col in contract.columns:
        if col.name not in reference.columns or col.name not in current.columns:
            continue
        if col.dtype in ("int", "float") and pd.api.types.is_numeric_dtype(reference[col.name]):
            score = psi(reference[col.name].dropna().to_numpy(), current[col.name].dropna().to_numpy())
            severity = "alert" if score >= 0.25 else ("warn" if score >= 0.10 else "ok")
            out[col.name] = dict(method="psi", score=round(score, 4), severity=severity)
        elif col.dtype == "str":
            chi2, p = chi_square_drift(reference[col.name], current[col.name])
            severity = "alert" if p < 0.001 else ("warn" if p < 0.01 else "ok")
            out[col.name] = dict(method="chi2", chi2=round(chi2, 3), p_value=round(p, 5), severity=severity)
    return out


# ---------- SLA detector ----------

def detect_sla_breach(df: pd.DataFrame, contract: Contract, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.utcnow()
    breach: dict[str, Any] = dict(table=contract.table, freshness_ok=True, completeness_ok=True, breaches=[])

    n = len(df)
    if n < contract.min_rows or n > contract.max_rows:
        breach["completeness_ok"] = False
        breach["breaches"].append(
            dict(type="completeness", observed_rows=n, expected_min=contract.min_rows, expected_max=contract.max_rows)
        )

    ts_col = next((c.name for c in contract.columns if c.dtype == "datetime"), None)
    if ts_col and ts_col in df.columns and pd.api.types.is_datetime64_any_dtype(df[ts_col]):
        last_ts = pd.to_datetime(df[ts_col].max())
        cutoff = now - timedelta(minutes=contract.freshness_minutes)
        if last_ts < cutoff:
            breach["freshness_ok"] = False
            breach["breaches"].append(
                dict(type="freshness", last_ts=str(last_ts), cutoff=str(cutoff))
            )
    return breach


# ---------- Aggregation ----------

def summarise_results(results: list[ExpectationResult]) -> dict[str, Any]:
    n_total = len(results)
    n_pass = sum(1 for r in results if r.success)
    violations = [
        dict(column=r.column, expectation=r.expectation, observed=r.observed, sample_failures=r.sample_failures)
        for r in results if not r.success
    ]
    return dict(
        passed=n_pass,
        total=n_total,
        compliance_pct=round(100.0 * n_pass / max(n_total, 1), 2),
        violations=violations,
    )
