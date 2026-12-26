from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import desc, text
from sqlalchemy.orm import Session
from app.api.scenarios import scenarios_router
from app.core.database import get_db
from app.core.security import check_login_rate_limit, create_access_token, get_current_user, require_planner, verify_password
from app.models.cashflow import BankAccount, CashTransaction, Invoice, UserAccount
from app.schemas.cashflow import InvoiceCreateIn, LoginIn, TransactionCreateIn, WhatIfInput
from app.services.categorizer import categorize_text
from app.services.forecast_engine import compute_liquidity_forecast

router = APIRouter(prefix="/api/v1", tags=["cashflow"])
router.include_router(scenarios_router)


def _sync_overdue_invoices(db: Session) -> None:
    today = date.today()
    updated = (
        db.query(Invoice)
        .filter(Invoice.status == "PENDING", Invoice.due_date < today)
        .update({"status": "OVERDUE"}, synchronize_session="fetch")
    )
    if updated:
        db.commit()


def _select_account_for_update(db: Session, bank_account_id: str | None = None) -> BankAccount | None:
    q = db.query(BankAccount)
    if bank_account_id:
        acct = q.filter(BankAccount.id == bank_account_id).with_for_update().first()
        if not acct:
            raise HTTPException(status_code=404, detail="Bank account not found")
        return acct
    return q.order_by(BankAccount.id).with_for_update().first()


@router.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "service": "cashflow-api"}
    except Exception:
        return JSONResponse(status_code=503, content={"status": "error", "detail": "Database unavailable"})


@router.post("/auth/login")
def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)):
    check_login_rate_limit(request, payload.email)
    user = db.query(UserAccount).filter_by(email=payload.email.strip().lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return {
        "access_token": create_access_token(user.email, user.role),
        "user": {"email": user.email, "full_name": user.full_name, "role": user.role},
    }


@router.get("/auth/me")
def me(user: dict = Depends(get_current_user)):
    return {"email": user["email"], "full_name": user["full_name"], "role": user["role"]}


@router.get("/overview")
def overview(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    _sync_overdue_invoices(db)
    accounts = db.query(BankAccount).order_by(BankAccount.id).all()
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
        "is_demo": any(a.is_demo for a in accounts),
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
    _sync_overdue_invoices(db)
    rows = db.query(Invoice).order_by(Invoice.due_date, Invoice.id).all()
    return [
        {"id": r.id, "direction": r.direction, "counterparty": r.counterparty, "category": r.category, "amount": float(r.amount), "due_date": r.due_date.isoformat(), "status": r.status}
        for r in rows
    ]


@router.post("/invoices", status_code=201)
def create_invoice(payload: InvoiceCreateIn, user: dict = Depends(require_planner), db: Session = Depends(get_db)):
    cat = (payload.category or categorize_text(payload.counterparty, 1 if payload.direction == "RECEIVABLE" else -1)).strip()
    inv_status = "OVERDUE" if payload.due_date < date.today() else "PENDING"
    inv = Invoice(direction=payload.direction, counterparty=payload.counterparty.strip(), category=cat, amount=payload.amount, due_date=payload.due_date, status=inv_status)
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return {"id": inv.id, "category": inv.category, "status": inv.status}


@router.post("/invoices/{invoice_id}/mark-paid")
def mark_invoice_paid(
    invoice_id: str,
    bank_account_id: str | None = Query(default=None),
    user: dict = Depends(require_planner),
    db: Session = Depends(get_db),
):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).with_for_update().first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if inv.status == "PAID":
        return {"id": inv.id, "status": "PAID"}
    inv.status = "PAID"
    signed_dec = Decimal(str(inv.amount)) if inv.direction == "RECEIVABLE" else -Decimal(str(inv.amount))
    acct = _select_account_for_update(db, bank_account_id)
    if acct:
        acct.current_balance = Decimal(str(acct.current_balance)) + signed_dec
    db.add(CashTransaction(
        tx_date=date.today(),
        description=f"Settled: {inv.counterparty}",
        amount=float(signed_dec),
        category=inv.category,
        bank_account_id=acct.id if acct else None,
        invoice_id=inv.id,
    ))
    db.commit()
    return {"id": inv.id, "status": "PAID"}


@router.get("/transactions")
def list_transactions(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(CashTransaction).order_by(desc(CashTransaction.tx_date), desc(CashTransaction.id)).limit(50).all()
    return [
        {"id": r.id, "tx_date": r.tx_date.isoformat(), "description": r.description, "amount": float(r.amount), "category": r.category, "bank_account_id": r.bank_account_id}
        for r in rows
    ]


@router.post("/transactions", status_code=201)
def add_transaction(payload: TransactionCreateIn, user: dict = Depends(require_planner), db: Session = Depends(get_db)):
    cat = (payload.category or categorize_text(payload.description, payload.amount)).strip()
    acct = _select_account_for_update(db, payload.bank_account_id)
    tx = CashTransaction(
        tx_date=payload.tx_date,
        description=payload.description.strip(),
        amount=payload.amount,
        category=cat,
        bank_account_id=acct.id if acct else None,
    )
    db.add(tx)
    if acct:
        acct.current_balance = Decimal(str(acct.current_balance)) + Decimal(str(payload.amount))
    db.commit()
    db.refresh(tx)
    return {"id": tx.id, "category": tx.category}
