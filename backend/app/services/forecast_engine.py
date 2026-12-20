from datetime import date, timedelta
import logging
import pandas as pd
from prophet import Prophet
from sqlalchemy.orm import Session
from app.models.cashflow import BankAccount, CashTransaction, Invoice
from app.schemas.cashflow import WhatIfInput

logger = logging.getLogger(__name__)


def _prophet_daily_baseline(txs: list[CashTransaction], horizon_days: int) -> pd.Series:
    today = date.today()
    future_dates = pd.date_range(today + timedelta(days=1), periods=horizon_days, freq="D")
    if len(txs) < 10:
        avg_daily = sum(float(t.amount) for t in txs) / max(1, len(txs)) if txs else 0.0
        return pd.Series([avg_daily * 0.25] * horizon_days, index=future_dates.date)

    df = pd.DataFrame([{"ds": pd.Timestamp(t.tx_date), "y": float(t.amount)} for t in txs])
    daily = df.groupby("ds", as_index=False)["y"].sum().sort_values("ds")
    if len(daily) < 6:
        mean_val = float(daily["y"].mean())
        return pd.Series([mean_val * 0.35] * horizon_days, index=future_dates.date)

    try:
        model = Prophet(daily_seasonality=False, weekly_seasonality=True, yearly_seasonality=False)
        model.fit(daily)
        future = model.make_future_dataframe(periods=horizon_days)
        forecast = model.predict(future)
        tail = forecast.tail(horizon_days).copy()
        tail["d"] = pd.to_datetime(tail["ds"]).dt.date
        return pd.Series(tail["yhat"].values, index=tail["d"])
    except Exception as exc:
        logger.warning("Prophet fallback to Pandas rolling baseline: %s", exc)
        mean_val = float(daily["y"].tail(14).mean())
        return pd.Series([mean_val * 0.35] * horizon_days, index=future_dates.date)


def compute_liquidity_forecast(db: Session, params: WhatIfInput) -> dict:
    accounts = db.query(BankAccount).all()
    starting_cash = sum(float(a.current_balance) for a in accounts)
    min_buffer = sum(float(a.minimum_buffer) for a in accounts) or 15000.0

    today = date.today()
    txs = db.query(CashTransaction).order_by(CashTransaction.tx_date).all()
    invoices = db.query(Invoice).filter(Invoice.status.in_(["PENDING", "OVERDUE"])).all()

    baseline_series = _prophet_daily_baseline(txs, params.horizon_days)
    growth_mult = 1.0 + (params.revenue_growth_pct / 100.0)
    extra_daily_outflow = params.extra_expense_monthly / 30.0

    # Map scheduled AR/AP after what-if shifts
    scheduled_map: dict[date, float] = {}
    late_alerts = []
    for inv in invoices:
        amt = float(inv.amount)
        if inv.direction == "RECEIVABLE":
            shifted_due = max(today + timedelta(days=1), inv.due_date + timedelta(days=params.receivable_delay_days))
            scheduled_map[shifted_due] = scheduled_map.get(shifted_due, 0.0) + amt * growth_mult
            if inv.due_date < today:
                days_late = (today - inv.due_date).days
                late_alerts.append({
                    "invoice_id": inv.id,
                    "direction": inv.direction,
                    "counterparty": inv.counterparty,
                    "amount": amt,
                    "due_date": inv.due_date.isoformat(),
                    "days_overdue": days_late,
                })
        else:
            shifted_due = max(today + timedelta(days=1), inv.due_date + timedelta(days=params.payable_deferral_days))
            scheduled_map[shifted_due] = scheduled_map.get(shifted_due, 0.0) - amt

    base_bal = starting_cash
    opt_bal = starting_cash
    stress_bal = starting_cash
    timeline = []
    shortfall_dates = []

    for day_offset in range(1, params.horizon_days + 1):
        d = today + timedelta(days=day_offset)
        prophet_net = float(baseline_series.get(d, 0.0)) * growth_mult
        sched_net = scheduled_map.get(d, 0.0)

        day_base = prophet_net + sched_net - extra_daily_outflow
        day_opt = (prophet_net * 1.15) + (sched_net if sched_net > 0 else sched_net * 0.9) - extra_daily_outflow * 0.5
        day_stress = (prophet_net * 0.75) + (sched_net * 0.8 if sched_net > 0 else sched_net * 1.1) - extra_daily_outflow * 1.2

        base_bal = round(base_bal + day_base, 2)
        opt_bal = round(opt_bal + day_opt, 2)
        stress_bal = round(stress_bal + day_stress, 2)

        if base_bal < min_buffer:
            shortfall_dates.append({"date": d.isoformat(), "projected_balance": base_bal, "deficit": round(min_buffer - base_bal, 2)})

        timeline.append({
            "date": d.isoformat(),
            "base": base_bal,
            "optimistic": opt_bal,
            "stress": stress_bal,
            "scheduled_net": round(sched_net, 2),
        })

    min_projected = min((p["base"] for p in timeline), default=starting_cash)
    avg_daily_burn = max(1.0, sum(abs(float(t.amount)) for t in txs if float(t.amount) < 0) / 30.0)
    runway_days = int(starting_cash / avg_daily_burn)

    return {
        "starting_cash": round(starting_cash, 2),
        "minimum_buffer": round(min_buffer, 2),
        "min_projected_base": round(min_projected, 2),
        "runway_days": runway_days,
        "shortfall_count": len(shortfall_dates),
        "first_shortfall": shortfall_dates[0] if shortfall_dates else None,
        "late_payment_alerts": late_alerts,
        "timeline": timeline,
    }
