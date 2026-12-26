from datetime import date, timedelta
import os
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_cashflow.db")
os.environ.setdefault("SEED_DEMO_ON_START", "true")

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_health_and_overview_alerts(client: TestClient):
    h = client.get("/api/v1/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    tok = _login(client, "finance@cashflow.demo")
    ov = client.get("/api/v1/overview", headers={"Authorization": f"Bearer {tok}"})
    assert ov.status_code == 200
    data = ov.json()
    assert data["total_cash"] > 0
    assert data["is_demo"] is True
    assert len(data["accounts"]) == 2
    assert len(data["late_payment_alerts"]) >= 1
    assert any(e["category"] == "PAYROLL" for e in data["expense_breakdown"])


def test_viewer_readonly_and_scenario_crud(client: TestClient):
    viewer_tok = _login(client, "viewer@cashflow.demo")
    vh = {"Authorization": f"Bearer {viewer_tok}"}

    assert client.post("/api/v1/invoices", headers=vh, json={
        "direction": "PAYABLE", "counterparty": "Test", "amount": 100, "due_date": date.today().isoformat(),
    }).status_code == 403

    assert client.post("/api/v1/transactions", headers=vh, json={
        "tx_date": date.today().isoformat(), "description": "Test", "amount": -50,
    }).status_code == 403

    # Unsaved simulation allowed for VIEWER; saving scenario_name must be 403
    assert client.post("/api/v1/forecast/simulate", headers=vh, json={"horizon_days": 30}).status_code == 200
    assert client.post("/api/v1/forecast/simulate", headers=vh, json={
        "horizon_days": 30, "scenario_name": "Viewer Write Attempt",
    }).status_code == 403

    owner_tok = _login(client, "owner@cashflow.demo")
    oh = {"Authorization": f"Bearer {owner_tok}"}

    # >120 chars must be 422, not 500
    assert client.post("/api/v1/forecast/simulate", headers=oh, json={
        "horizon_days": 30, "scenario_name": "x" * 121,
    }).status_code == 422

    sim = client.post("/api/v1/forecast/simulate", headers=oh, json={
        "horizon_days": 45, "receivable_delay_days": 30, "payable_deferral_days": 0,
        "revenue_growth_pct": -15.0, "extra_expense_monthly": 24000.0, "scenario_name": "Stress Delay Test",
    })
    assert sim.status_code == 200
    sim_data = sim.json()
    assert len(sim_data["timeline"]) == 45
    assert sim_data["shortfall_count"] > 0
    sc_id = sim_data["saved_scenario_id"]

    listed = client.get("/api/v1/scenarios", headers=oh)
    assert listed.status_code == 200
    assert any(s["id"] == sc_id for s in listed.json())

    assert client.delete(f"/api/v1/scenarios/{sc_id}", headers=vh).status_code == 403
    assert client.delete(f"/api/v1/scenarios/{sc_id}", headers=oh).status_code == 200
    assert client.delete(f"/api/v1/scenarios/{sc_id}", headers=oh).status_code == 404


def test_create_settle_invoice_idempotent_and_transactions(client: TestClient):
    tok = _login(client, "finance@cashflow.demo")
    headers = {"Authorization": f"Bearer {tok}"}

    ov_before = client.get("/api/v1/overview", headers=headers).json()
    before = ov_before["total_cash"]
    acct_id = ov_before["accounts"][1]["id"]

    inv = client.post("/api/v1/invoices", headers=headers, json={
        "direction": "RECEIVABLE", "counterparty": "Northwind Retainer",
        "amount": 5000.0, "due_date": (date.today() + timedelta(days=3)).isoformat(),
    })
    assert inv.status_code == 201
    inv_id = inv.json()["id"]

    settled1 = client.post(f"/api/v1/invoices/{inv_id}/mark-paid", headers=headers)
    assert settled1.status_code == 200
    settled2 = client.post(f"/api/v1/invoices/{inv_id}/mark-paid", headers=headers)
    assert settled2.status_code == 200

    after = client.get("/api/v1/overview", headers=headers).json()["total_cash"]
    assert after == pytest.approx(before + 5000.0, abs=0.01)

    # Zero amount transaction rejected with 422
    assert client.post("/api/v1/transactions", headers=headers, json={
        "tx_date": date.today().isoformat(), "description": "Zero tx", "amount": 0.0,
    }).status_code == 422

    tx = client.post("/api/v1/transactions", headers=headers, json={
        "tx_date": date.today().isoformat(), "description": "AWS Cloud Monthly",
        "amount": -250.0, "bank_account_id": acct_id,
    })
    assert tx.status_code == 201
    assert tx.json()["category"] == "SOFTWARE_CLOUD"
    txs = client.get("/api/v1/transactions", headers=headers).json()
    assert any(t["id"] == tx.json()["id"] and t["bank_account_id"] == acct_id for t in txs)
