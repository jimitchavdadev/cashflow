from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_planner
from app.models.cashflow import WhatIfScenario
from app.schemas.cashflow import WhatIfInput
from app.services.forecast_engine import compute_liquidity_forecast

scenarios_router = APIRouter()


@scenarios_router.post("/forecast/simulate")
def simulate_forecast(payload: WhatIfInput, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.scenario_name and user["role"] not in {"OWNER", "FINANCE_MANAGER"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Read-only role cannot save scenarios")

    result = compute_liquidity_forecast(db, payload)
    if payload.scenario_name:
        sc = WhatIfScenario(
            name=payload.scenario_name,
            horizon_days=payload.horizon_days,
            receivable_delay_days=payload.receivable_delay_days,
            payable_deferral_days=payload.payable_deferral_days,
            revenue_growth_pct=payload.revenue_growth_pct,
            extra_expense_monthly=payload.extra_expense_monthly,
            created_by_id=user["id"],
        )
        db.add(sc)
        db.commit()
        db.refresh(sc)
        result["saved_scenario_id"] = sc.id
    return result


@scenarios_router.get("/scenarios")
def list_scenarios(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(WhatIfScenario).order_by(desc(WhatIfScenario.created_at)).limit(25).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "horizon_days": r.horizon_days,
            "receivable_delay_days": r.receivable_delay_days,
            "payable_deferral_days": r.payable_deferral_days,
            "revenue_growth_pct": r.revenue_growth_pct,
            "extra_expense_monthly": r.extra_expense_monthly,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@scenarios_router.delete("/scenarios/{scenario_id}")
def delete_scenario(scenario_id: str, user: dict = Depends(require_planner), db: Session = Depends(get_db)):
    sc = db.get(WhatIfScenario, scenario_id)
    if not sc:
        raise HTTPException(status_code=404, detail="Scenario not found")
    db.delete(sc)
    db.commit()
    return {"deleted": scenario_id}
