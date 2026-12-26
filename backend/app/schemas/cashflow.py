from datetime import date
import math
from pydantic import BaseModel, Field, field_validator


class LoginIn(BaseModel):
    email: str = Field(min_length=5, max_length=160, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=1, max_length=128)


class InvoiceCreateIn(BaseModel):
    direction: str = Field(pattern="^(RECEIVABLE|PAYABLE)$")
    counterparty: str = Field(min_length=2, max_length=160)
    category: str | None = Field(default=None, max_length=64)
    amount: float = Field(gt=0, allow_inf_nan=False)
    due_date: date


class TransactionCreateIn(BaseModel):
    tx_date: date
    description: str = Field(min_length=2, max_length=200)
    amount: float = Field(allow_inf_nan=False)
    category: str | None = Field(default=None, max_length=64)
    bank_account_id: str | None = Field(default=None, max_length=36)

    @field_validator("amount")
    @classmethod
    def amount_must_be_nonzero_finite(cls, v: float) -> float:
        if not math.isfinite(v) or v == 0.0:
            raise ValueError("Transaction amount must be a finite non-zero number")
        return v


class WhatIfInput(BaseModel):
    horizon_days: int = Field(default=60, ge=14, le=180)
    receivable_delay_days: int = Field(default=0, ge=0, le=60)
    payable_deferral_days: int = Field(default=0, ge=0, le=60)
    revenue_growth_pct: float = Field(default=0.0, ge=-50.0, le=100.0, allow_inf_nan=False)
    extra_expense_monthly: float = Field(default=0.0, ge=0.0, le=500000.0, allow_inf_nan=False)
    scenario_name: str | None = Field(default=None, max_length=120)

    @field_validator("scenario_name")
    @classmethod
    def normalize_scenario_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        stripped = v.strip()
        return stripped if stripped else None
