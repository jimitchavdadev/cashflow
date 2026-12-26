from datetime import date, datetime, timezone
import uuid
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserAccount(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('OWNER', 'FINANCE_MANAGER', 'VIEWER')", name="ck_users_role"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(32), default="FINANCE_MANAGER")
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class BankAccount(Base):
    __tablename__ = "bank_accounts"
    __table_args__ = (
        CheckConstraint("minimum_buffer >= 0", name="ck_bank_accounts_min_buffer"),
    )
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
    __table_args__ = (
        CheckConstraint("direction IN ('RECEIVABLE', 'PAYABLE')", name="ck_invoices_direction"),
        CheckConstraint("status IN ('PENDING', 'OVERDUE', 'PAID')", name="ck_invoices_status"),
        CheckConstraint("amount > 0", name="ck_invoices_amount_pos"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    direction: Mapped[str] = mapped_column(String(16), index=True)
    counterparty: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(64))
    amount: Mapped[float] = mapped_column(Numeric(14, 2))
    due_date: Mapped[date] = mapped_column(Date, index=True)
    status: Mapped[str] = mapped_column(String(16), default="PENDING", index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CashTransaction(Base):
    __tablename__ = "cash_transactions"
    __table_args__ = (
        CheckConstraint("amount != 0", name="ck_cash_tx_nonzero"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tx_date: Mapped[date] = mapped_column(Date, index=True)
    description: Mapped[str] = mapped_column(String(200))
    amount: Mapped[float] = mapped_column(Numeric(14, 2))
    category: Mapped[str] = mapped_column(String(64), index=True)
    bank_account_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("bank_accounts.id"), nullable=True)
    invoice_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("invoices.id"), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class WhatIfScenario(Base):
    __tablename__ = "what_if_scenarios"
    __table_args__ = (
        CheckConstraint("horizon_days >= 14 AND horizon_days <= 180", name="ck_scenarios_horizon"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(120))
    horizon_days: Mapped[int] = mapped_column(default=60)
    receivable_delay_days: Mapped[int] = mapped_column(default=0)
    payable_deferral_days: Mapped[int] = mapped_column(default=0)
    revenue_growth_pct: Mapped[float] = mapped_column(Float, default=0.0)
    extra_expense_monthly: Mapped[float] = mapped_column(Float, default=0.0)
    created_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
