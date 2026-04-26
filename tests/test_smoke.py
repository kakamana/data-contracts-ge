from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_contracts_listed() -> None:
    r = client.get("/contracts")
    assert r.status_code == 200
    body = r.json()
    assert {"customers", "orders", "products", "events", "payments"}.issubset(body.keys())


def test_validate_clean_batch() -> None:
    rows = [
        dict(
            order_id=1, customer_id=10, ts="2024-06-01T10:00:00",
            amount=12.5, currency="USD", status="paid",
        ),
        dict(
            order_id=2, customer_id=11, ts="2024-06-01T10:05:00",
            amount=9.0, currency="USD", status="created",
        ),
    ]
    r = client.post("/validate", json={"contract_id": "orders", "rows": rows})
    assert r.status_code == 200
    body = r.json()
    assert "compliance_pct" in body
    assert "violations" in body
    assert "sla_breach" in body


def test_validate_unknown_contract() -> None:
    r = client.post("/validate", json={"contract_id": "nope", "rows": [{}]})
    assert r.status_code == 404


def test_psi_zero_for_replicate() -> None:
    import numpy as np

    from data_contracts.models import psi

    rng = np.random.default_rng(0)
    x = rng.normal(size=2_000)
    assert psi(x, x) < 1e-3
