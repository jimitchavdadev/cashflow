from datetime import date, datetime, timezone
import uuid
from sqlalchemy import Boolean, Date, DateTime, Float, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserAccount(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(32), default="FINANCE_MANAGER")
    password_hash: Mapped[str] = mapped_column(String(128))


class BankAccount(Base):
    __tablename__ = "bank_accounts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(120))
    institution: Mapped[str] = mapped_column(String(120))
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    current_balance: Mapped[float] = mapped_column(Numeric(14, 2))
    minimum_buffer: Mapped[float] = mapped_column(Numeric(14, 2), default=15000.00)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class Invoice(Base):
    """Receivables (AR) and Payables (AP) scheduled cash items."""
    __tablename__ = "invoices"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    direction: Mapped[str] = mapped_column(String(16), index=True)  # RECEIVABLE | PAYABLE
    counterparty: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(64))
    amount: Mapped[float] = mapped_column(Numeric(14, 2))
    due_date: Mapped[date] = mapped_column(Date, index=True)
    status: Mapped[str] = mapped_column(String(16), default="PENDING", index=True)  # PENDING | OVERDUE | PAID
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CashTransaction(Base):
    __tablename__ = "cash_transactions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tx_date: Mapped[date] = mapped_column(Date, index=True)
    description: Mapped[str] = mapped_column(String(200))
    amount: Mapped[float] = mapped_column(Numeric(14, 2))  # positive inflow, negative outflow
    category: Mapped[str] = mapped_column(String(64), index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class WhatIfScenario(Base):
    __tablename__ = "what_if_scenarios"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(120))
    receivable_delay_days: Mapped[int] = mapped_column(default=0)
    payable_deferral_days: Mapped[int] = mapped_column(default=0)
    revenue_growth_pct: Mapped[float] = mapped_column(Float, default=0.0)
    extra_expense_monthly: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
