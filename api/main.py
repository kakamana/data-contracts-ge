"""FastAPI for Data Contracts + GE.

Endpoints:
    GET  /health
    POST /validate         - validate one batch
    GET  /sla_dashboard    - rolling compliance + breach history
    GET  /contracts        - list contracts
"""
from __future__ import annotations

from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Data Contracts + GE", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ValidateRequest(BaseModel):
    contract_id: str = Field(..., description="Table name, e.g. 'orders'")
    rows: list[dict[str, Any]] = Field(..., description="Batch of records to validate")
    reference_rows: list[dict[str, Any]] | None = Field(
        default=None, description="Optional historical batch for drift quantification"
    )


class Violation(BaseModel):
    column: str
    expectation: str
    observed: Any
    sample_failures: list[Any] = []


class ValidateResponse(BaseModel):
    pass_: bool = Field(..., alias="pass")
    contract_id: str
    producer_team: str
    contract_version: int
    compliance_pct: float
    violations: list[Violation]
    sla_breach: bool
    sla: dict[str, Any]
    drift_summary: dict[str, Any]

    class Config:
        populate_by_name = True


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/contracts")
def list_contracts() -> dict[str, Any]:
    try:
        from data_contracts.serve import _get_contracts

        contracts = _get_contracts()
        return {
            t: dict(
                version=c.version,
                producer_team=c.producer_team,
                freshness_minutes=c.freshness_minutes,
                columns=[col.name for col in c.columns],
            )
            for t, c in contracts.items()
        }
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/validate", response_model=ValidateResponse, response_model_by_alias=True)
def validate(req: ValidateRequest) -> ValidateResponse:
    try:
        from data_contracts.serve import validate_batch

        df = pd.DataFrame(req.rows)
        ref = pd.DataFrame(req.reference_rows) if req.reference_rows else None
        # Ensure datetime dtypes for any column that looks like a timestamp
        for col in df.columns:
            if "date" in col or col == "ts":
                df[col] = pd.to_datetime(df[col], errors="coerce")
                if ref is not None and col in ref.columns:
                    ref[col] = pd.to_datetime(ref[col], errors="coerce")
        result = validate_batch(req.contract_id, df, reference=ref)
        return ValidateResponse(
            **{
                "pass": result["pass_"],
                "contract_id": result["table"],
                "producer_team": result["producer_team"],
                "contract_version": result["contract_version"],
                "compliance_pct": result["compliance_pct"],
                "violations": result["violations"],
                "sla_breach": result["sla_breach"],
                "sla": result["sla"],
                "drift_summary": result["drift_summary"],
            }
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/sla_dashboard")
def sla_dashboard() -> dict[str, Any]:
    try:
        from data_contracts.serve import sla_dashboard as _sd

        return _sd()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
