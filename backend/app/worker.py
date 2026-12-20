from celery import Celery
from app.core.config import settings
from app.core.database import SessionLocal
from app.schemas.cashflow import WhatIfInput
from app.services.forecast_engine import compute_liquidity_forecast

celery_app = Celery("cashflow", broker=settings.celery_broker_url, backend=settings.celery_result_backend)


@celery_app.task(name="cashflow.recompute_forecast")
def recompute_forecast_task(horizon_days: int = 60) -> dict:
    db = SessionLocal()
    try:
        return compute_liquidity_forecast(db, WhatIfInput(horizon_days=horizon_days))
    finally:
        db.close()
