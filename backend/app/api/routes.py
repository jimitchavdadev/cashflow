from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import create_access_token, get_current_user, require_planner, verify_password
from app.models.cashflow import BankAccount, CashTransaction, Invoice, UserAccount, WhatIfScenario
from app.schemas.cashflow import InvoiceCreateIn, LoginIn, TransactionCreateIn, WhatIfInput
from app.services.categorizer import categorize_text
from app.services.forecast_engine import compute_liquidity_forecast

router = APIRouter(prefix="/api/v1", tags=["cashflow"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.query(BankAccount).count()
    return {"status": "ok", "service": "cashflow-api"}


@router.post("/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(UserAccount).filter_by(email=payload.email.strip().lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return {
        "access_token": create_access_token(user.email, user.role),
        "user": {"email": user.email, "full_name": user.full_name, "role": user.role},
    }


@router.get("/auth/me")
def me(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    acc = db.query(UserAccount).filter_by(email=user["email"]).first()
    if not acc:
        raise HTTPException(status_code=404, detail="User not found")
    return {"email": acc.email, "full_name": acc.full_name, "role": acc.role}


@router.get("/overview")
def overview(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    accounts = db.query(BankAccount).all()
    forecast = compute_liquidity_forecast(db, WhatIfInput(horizon_days=45))
    txs = db.query(CashTransaction).all()
    cat_totals: dict[str, float] = {}
    for tx in txs:
        amt = float(tx.amount)
        if amt < 0:
            cat_totals[tx.category] = round(cat_totals.get(tx.category, 0.0) + abs(amt), 2)
    invoices = db.query(Invoice).all()
    ar_pending = sum(float(i.amount) for i in invoices if i.direction == "RECEIVABLE" and i.status != "PAID")
    ap_pending = sum(float(i.amount) for i in invoices if i.direction == "PAYABLE" and i.status != "PAID")
    return {
        "accounts": [
            {"id": a.id, "name": a.name, "institution": a.institution, "current_balance": float(a.current_balance), "minimum_buffer": float(a.minimum_buffer), "is_demo": a.is_demo}
            for a in accounts
        ],
        "total_cash": forecast["starting_cash"],
        "ar_pending": round(ar_pending, 2),
        "ap_pending": round(ap_pending, 2),
        "runway_days": forecast["runway_days"],
        "first_shortfall": forecast["first_shortfall"],
        "late_payment_alerts": forecast["late_payment_alerts"],
        "expense_breakdown": [{"category": k, "total": v} for k, v in sorted(cat_totals.items(), key=lambda kv: -kv[1])],
    }


@router.get("/invoices")
def list_invoices(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Invoice).order_by(Invoice.due_date).all()
    return [
        {
            "id": r.id,
            "direction": r.direction,
            "counterparty": r.counterparty,
            "category": r.category,
            "amount": float(r.amount),
            "due_date": r.due_date.isoformat(),
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/invoices", status_code=201)
def create_invoice(payload: InvoiceCreateIn, user: dict = Depends(require_planner), db: Session = Depends(get_db)):
    cat = payload.category or categorize_text(payload.counterparty, 1 if payload.direction == "RECEIVABLE" else -1)
    inv = Invoice(
        direction=payload.direction,
        counterparty=payload.counterparty,
        category=cat,
        amount=payload.amount,
        due_date=payload.due_date,
        status="PENDING",
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return {"id": inv.id, "category": inv.category, "status": inv.status}


@router.post("/invoices/{invoice_id}/mark-paid")
def mark_invoice_paid(invoice_id: str, user: dict = Depends(require_planner), db: Session = Depends(get_db)):
    inv = db.get(Invoice, invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if inv.status == "PAID":
        return {"id": inv.id, "status": "PAID"}
    inv.status = "PAID"
    signed_amt = float(inv.amount) if inv.direction == "RECEIVABLE" else -float(inv.amount)
    acct = db.query(BankAccount).first()
    if acct:
        acct.current_balance = float(acct.current_balance) + signed_amt
    db.add(CashTransaction(tx_date=inv.due_date, description=f"Settled: {inv.counterparty}", amount=signed_amt, category=inv.category))
    db.commit()
    return {"id": inv.id, "status": "PAID"}


@router.get("/transactions")
def list_transactions(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(CashTransaction).order_by(desc(CashTransaction.tx_date)).limit(50).all()
    return [
        {"id": r.id, "tx_date": r.tx_date.isoformat(), "description": r.description, "amount": float(r.amount), "category": r.category}
        for r in rows
    ]


@router.post("/transactions", status_code=201)
def add_transaction(payload: TransactionCreateIn, user: dict = Depends(require_planner), db: Session = Depends(get_db)):
    cat = payload.category or categorize_text(payload.description, payload.amount)
    tx = CashTransaction(tx_date=payload.tx_date, description=payload.description, amount=payload.amount, category=cat)
    db.add(tx)
    acct = db.query(BankAccount).first()
    if acct:
        acct.current_balance = float(acct.current_balance) + payload.amount
    db.commit()
    db.refresh(tx)
    return {"id": tx.id, "category": tx.category}


@router.post("/forecast/simulate")
def simulate_forecast(payload: WhatIfInput, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    result = compute_liquidity_forecast(db, payload)
    if payload.scenario_name:
        db.add(
            WhatIfScenario(
                name=payload.scenario_name,
                receivable_delay_days=payload.receivable_delay_days,
                payable_deferral_days=payload.payable_deferral_days,
                revenue_growth_pct=payload.revenue_growth_pct,
                extra_expense_monthly=payload.extra_expense_monthly,
            )
        )
        db.commit()
    return result
