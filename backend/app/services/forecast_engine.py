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
    if not txs:
        return pd.Series([0.0] * horizon_days, index=future_dates.date)

    df = pd.DataFrame([{"ds": pd.Timestamp(t.tx_date), "y": float(t.amount)} for t in txs])
    daily_raw = df.groupby("ds", as_index=False)["y"].sum().sort_values("ds")

    # Fill missing zero-transaction calendar days so Prophet learns true daily cadence
    start_ds = daily_raw["ds"].min()
    end_ds = max(daily_raw["ds"].max(), pd.Timestamp(today))
    full_range = pd.date_range(start_ds, end_ds, freq="D")
    daily = daily_raw.set_index("ds").reindex(full_range, fill_value=0.0).rename_axis("ds").reset_index()

    if len(daily_raw) < 6:
        mean_val = float(daily["y"].mean())
        return pd.Series([mean_val] * horizon_days, index=future_dates.date)

    try:
        model = Prophet(daily_seasonality=False, weekly_seasonality=True, yearly_seasonality=False)
        model.fit(daily)
        days_ahead = max(horizon_days, (future_dates[-1].date() - end_ds.date()).days)
        future = model.make_future_dataframe(periods=days_ahead)
        forecast = model.predict(future)
        forecast["d"] = pd.to_datetime(forecast["ds"]).dt.date
        by_date = forecast.set_index("d")["yhat"]
        fallback_mean = float(daily["y"].tail(14).mean())
        aligned = by_date.reindex(future_dates.date).fillna(fallback_mean)
        return aligned
    except Exception as exc:
        logger.warning("Prophet fallback to Pandas rolling baseline: %s", exc)
        mean_val = float(daily["y"].tail(14).mean())
        return pd.Series([mean_val] * horizon_days, index=future_dates.date)


def _compute_runway_days(starting_cash: float, txs: list[CashTransaction], today: date) -> int:
    recent_cutoff = today - timedelta(days=30)
    outflows = [abs(float(t.amount)) for t in txs if float(t.amount) < 0 and t.tx_date >= recent_cutoff]
    if not outflows:
        outflows = [abs(float(t.amount)) for t in txs if float(t.amount) < 0]
    avg_daily_burn = max(1.0, sum(outflows) / 30.0)
    return max(0, int(starting_cash / avg_daily_burn))


def compute_liquidity_forecast(db: Session, params: WhatIfInput) -> dict:
    accounts = db.query(BankAccount).order_by(BankAccount.id).all()
    starting_cash = sum(float(a.current_balance) for a in accounts)
    min_buffer = sum(float(a.minimum_buffer) for a in accounts) or 15000.0

    today = date.today()
    txs = db.query(CashTransaction).order_by(CashTransaction.tx_date).all()
    invoices = db.query(Invoice).filter(Invoice.status.in_(["PENDING", "OVERDUE"])).all()

    baseline_series = _prophet_daily_baseline(txs, params.horizon_days)
    growth_mult = 1.0 + (params.revenue_growth_pct / 100.0)
    extra_daily_outflow = params.extra_expense_monthly / 30.0

    # Map scheduled AR/AP after what-if shifts (do not scale already-issued AR invoices)
    scheduled_map: dict[date, float] = {}
    late_alerts = []
    for inv in invoices:
        amt = float(inv.amount)
        if inv.direction == "RECEIVABLE":
            shifted_due = max(today + timedelta(days=1), inv.due_date + timedelta(days=params.receivable_delay_days))
            scheduled_map[shifted_due] = scheduled_map.get(shifted_due, 0.0) + amt
            if inv.due_date < today:
                late_alerts.append({
                    "invoice_id": inv.id,
                    "direction": inv.direction,
                    "counterparty": inv.counterparty,
                    "amount": amt,
                    "due_date": inv.due_date.isoformat(),
                    "days_overdue": (today - inv.due_date).days,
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
        raw_net = float(baseline_series.get(d, 0.0))
        prophet_net = raw_net * growth_mult if raw_net > 0 else raw_net
        sched_net = scheduled_map.get(d, 0.0)

        day_base = prophet_net + sched_net - extra_daily_outflow
        opt_prophet = prophet_net * (1.15 if prophet_net >= 0 else 0.85)
        stress_prophet = prophet_net * (0.75 if prophet_net >= 0 else 1.25)
        day_opt = opt_prophet + (sched_net if sched_net >= 0 else sched_net * 0.9) - extra_daily_outflow * 0.5
        day_stress = stress_prophet + (sched_net * 0.8 if sched_net >= 0 else sched_net * 1.1) - extra_daily_outflow * 1.2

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
    return {
        "starting_cash": round(starting_cash, 2),
        "minimum_buffer": round(min_buffer, 2),
        "min_projected_base": round(min_projected, 2),
        "runway_days": _compute_runway_days(starting_cash, txs, today),
        "shortfall_count": len(shortfall_dates),
        "first_shortfall": shortfall_dates[0] if shortfall_dates else None,
        "late_payment_alerts": late_alerts,
        "timeline": timeline,
    }
