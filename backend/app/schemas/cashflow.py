from datetime import date
from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    email: str
    password: str


class InvoiceCreateIn(BaseModel):
    direction: str = Field(pattern="^(RECEIVABLE|PAYABLE)$")
    counterparty: str = Field(min_length=2, max_length=160)
    category: str | None = None
    amount: float = Field(gt=0)
    due_date: date


class TransactionCreateIn(BaseModel):
    tx_date: date
    description: str = Field(min_length=2, max_length=200)
    amount: float
    category: str | None = None


class WhatIfInput(BaseModel):
    horizon_days: int = Field(default=60, ge=14, le=180)
    receivable_delay_days: int = Field(default=0, ge=0, le=60)
    payable_deferral_days: int = Field(default=0, ge=0, le=60)
    revenue_growth_pct: float = Field(default=0.0, ge=-50.0, le=100.0)
    extra_expense_monthly: float = Field(default=0.0, ge=0.0, le=500000.0)
    scenario_name: str | None = None
