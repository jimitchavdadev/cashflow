from datetime import date, timedelta
import os
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_cashflow.db")
os.environ.setdefault("SEED_DEMO_ON_START", "true")

from app.core.config import Settings  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password, verify_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models.cashflow import CashTransaction, UserAccount  # noqa: E402
from app.schemas.cashflow import WhatIfInput  # noqa: E402
from app.services.forecast_engine import compute_liquidity_forecast  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:
        yield c


def test_per_user_salt_and_prod_config_guard():
    h1 = hash_password("DemoPass123!")
    h2 = hash_password("DemoPass123!")
    assert h1 != h2
    assert h1.startswith("pbkdf2_sha256$120000$")
    assert verify_password("DemoPass123!", h1) is True
    assert verify_password("WrongPass", h1) is False

    with pytest.raises(ValueError):
        Settings(environment="production", jwt_secret="")
    with pytest.raises(ValueError):
        Settings(environment="production", jwt_secret="cashflow-dev-jwt-secret-minimum-32-bytes")
    prod = Settings(environment="production", jwt_secret="a-very-strong-production-secret-key-32plus")
    assert prod.environment == "production"


def test_auth_errors_and_inactive_user(client: TestClient):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer bad.jwt.token"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "finance@cashflow.demo", "password": "wrong"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "not-an-email", "password": "x"}).status_code == 422

    res = client.post("/api/v1/auth/login", json={"email": "viewer@cashflow.demo", "password": "DemoPass123!"})
    tok = res.json()["access_token"]
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 200

    db = SessionLocal()
    try:
        u = db.query(UserAccount).filter_by(email="viewer@cashflow.demo").first()
        u.is_active = False
        db.commit()
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 401
        u.is_active = True
        db.commit()
    finally:
        db.close()


def test_forecast_no_sign_inversion_and_ar_not_scaled(client: TestClient):
    db = SessionLocal()
    try:
        # Add heavy negative cash transactions so prophet_net < 0
        today = date.today()
        for d_off in range(1, 15):
            db.add(CashTransaction(
                tx_date=today - timedelta(days=d_off),
                description="Heavy burn test",
                amount=-5000.0,
                category="OPERATING_OTHER",
            ))
        db.commit()

        base_sim = compute_liquidity_forecast(db, WhatIfInput(horizon_days=30, revenue_growth_pct=0.0, extra_expense_monthly=3000.0))
        grow_sim = compute_liquidity_forecast(db, WhatIfInput(horizon_days=30, revenue_growth_pct=50.0, extra_expense_monthly=3000.0))

        # Optimistic must ALWAYS be >= Base >= Stress (no sign inversion)
        for pt in base_sim["timeline"]:
            assert pt["optimistic"] >= pt["base"] >= pt["stress"]

        # Issued AR/AP scheduled_net must NOT be scaled by revenue_growth_pct
        for p1, p2 in zip(base_sim["timeline"], grow_sim["timeline"]):
            assert p1["scheduled_net"] == p2["scheduled_net"]
    finally:
        db.close()
