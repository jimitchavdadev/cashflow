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


def test_overview_categorization_and_late_alerts(client: TestClient):
    tok = _login(client, "finance@cashflow.demo")
    headers = {"Authorization": f"Bearer {tok}"}

    ov = client.get("/api/v1/overview", headers=headers)
    assert ov.status_code == 200
    data = ov.json()
    assert data["total_cash"] > 0
    assert len(data["late_payment_alerts"]) >= 1
    assert any(e["category"] == "PAYROLL" for e in data["expense_breakdown"])


def test_viewer_readonly_and_whatif_shortfall_simulation(client: TestClient):
    viewer_tok = _login(client, "viewer@cashflow.demo")
    blocked = client.post(
        "/api/v1/invoices",
        headers={"Authorization": f"Bearer {viewer_tok}"},
        json={"direction": "PAYABLE", "counterparty": "Test", "amount": 100, "due_date": date.today().isoformat()},
    )
    assert blocked.status_code == 403

    tok = _login(client, "owner@cashflow.demo")
    headers = {"Authorization": f"Bearer {tok}"}

    # Simulate delayed receivables & extra monthly expense triggering shortfall
    sim = client.post(
        "/api/v1/forecast/simulate",
        headers=headers,
        json={
            "horizon_days": 45,
            "receivable_delay_days": 30,
            "payable_deferral_days": 0,
            "revenue_growth_pct": -15.0,
            "extra_expense_monthly": 24000.0,
            "scenario_name": "Stress Delay Test",
        },
    )
    assert sim.status_code == 200
    sim_data = sim.json()
    assert len(sim_data["timeline"]) == 45
    assert sim_data["shortfall_count"] > 0
    assert sim_data["first_shortfall"] is not None


def test_create_and_settle_invoice_updates_cash_balance(client: TestClient):
    tok = _login(client, "finance@cashflow.demo")
    headers = {"Authorization": f"Bearer {tok}"}

    before = client.get("/api/v1/overview", headers=headers).json()["total_cash"]
    inv = client.post(
        "/api/v1/invoices",
        headers=headers,
        json={
            "direction": "RECEIVABLE",
            "counterparty": "Northwind Retainer",
            "amount": 5000.0,
            "due_date": (date.today() + timedelta(days=3)).isoformat(),
        },
    )
    assert inv.status_code == 201
    inv_id = inv.json()["id"]

    settled = client.post(f"/api/v1/invoices/{inv_id}/mark-paid", headers=headers)
    assert settled.status_code == 200
    after = client.get("/api/v1/overview", headers=headers).json()["total_cash"]
    assert after == pytest.approx(before + 5000.0, abs=0.01)
