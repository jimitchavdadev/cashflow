# Remediation Report

## Changes Implemented
- **Backend Core & Security:**
  - `backend/app/core/config.py`: Added `environment`, `validate_security_settings` validator (enforces `JWT_SECRET >= 32` in production), and `seed_demo_on_start: bool = False`.
  - `backend/app/core/security.py`: Added per-user 16-byte salted PBKDF2 hashing, sliding-window `/auth/login` rate limiter, and DB-backed `get_current_user` (`is_active` + live role).
  - `backend/app/main.py`: Restricted CORS methods/headers.
- **Database, Schemas & Forecast Engine:**
  - `backend/app/models/cashflow.py`: Added `CheckConstraint`s, `ForeignKey`s (`bank_account_id`, `invoice_id`, `created_by_id`), `is_active`, and `horizon_days`.
  - `backend/app/schemas/cashflow.py`: Added email regex, `max_length=120` on `scenario_name`, and finite non-zero validator on `TransactionCreateIn.amount`.
  - `backend/app/services/forecast_engine.py`: Fixed sign-inversion on negative `prophet_net`, padded missing zero-transaction calendar days, aligned Prophet horizon to `today`, and stopped scaling issued AR invoices by `revenue_growth_pct`.
- **API & Frontend:**
  - `backend/app/api/routes.py` & `backend/app/api/scenarios.py`: Added `503` DB health check, `_sync_overdue_invoices`, `FOR UPDATE` locking + `date.today()` settlement date, planner-only scenario persistence, and `GET/DELETE /scenarios`.
  - `frontend/app.vue`, `InvoiceQueue.vue`, `WhatIfPlanner.vue`, `ForecastChart.vue`, `TransactionLedger.vue`: Added `<form>` login, `try/catch` error alerts, loading/disabled states, logout state reset, dynamic `is_demo` badge, bank account strip, transaction ledger, saved scenarios UI, chart axes, and responsive tablet/mobile grid fixes.
