# Feature Verification Matrix

| Feature | UI (`frontend/`) | Backend (`backend/`) | Database (`models/cashflow.py`) | Tests (`tests/`) | Final Status |
|---|---|---|---|---|---|
| **Health Check** | N/A (infra probe) | `GET /api/v1/health` (`SELECT 1`, 503 on error) | `bank_accounts` / DB ping | `test_health_and_overview_alerts` | **Verified** |
| **Auth & RBAC** | `app.vue` `<form>` login, Enter submit, error alert, `Sign Out` | `POST /auth/login` (rate-limited), `GET /auth/me`, DB-checked `get_current_user` | `users` (`is_active`, `ck_users_role`) | `test_auth_errors_and_inactive_user`, `test_per_user_salt_and_prod_config_guard`, E2E | **Verified** |
| **Cash Overview & Runway** | `app.vue` KPI cards, accounts strip, alerts, expense breakdown | `GET /api/v1/overview` (`is_demo`, `accounts`, `_sync_overdue_invoices`) | `bank_accounts`, `invoices`, `cash_transactions` | `test_health_and_overview_alerts`, E2E | **Verified** |
| **AR/AP Invoice Management** | `InvoiceQueue.vue` (add, settle, busy/disabled states, empty state) | `GET/POST /invoices`, `POST /invoices/{id}/mark-paid` (`FOR UPDATE`, idempotent, `today` tx_date) | `invoices` (`ck_invoices_*`) | `test_create_settle_invoice_idempotent_and_transactions`, E2E (`reload()` persistence) | **Verified** |
| **Cash Transactions & Categorizer** | `TransactionLedger.vue` (list, record, account selector) | `GET/POST /transactions` (`FOR UPDATE`, non-zero finite validation) | `cash_transactions` (`ck_cash_tx_nonzero`, FKs) | `test_create_settle_invoice_idempotent_and_transactions`, E2E | **Verified** |
| **3-Scenario Forecasting** | `ForecastChart.vue` (axes, ticks, buffer line) + shortfall banner | `forecast_engine.py` (daily calendar padding, `today` alignment, fixed sign-inversion, unscaled AR) | `bank_accounts`, `invoices`, `cash_transactions` | `test_forecast_no_sign_inversion_and_ar_not_scaled`, E2E | **Verified** |
| **What-If Scenarios** | `WhatIfPlanner.vue` (aligned sliders, save, load, delete) | `POST /forecast/simulate` (planner-only save), `GET/DELETE /scenarios` | `what_if_scenarios` (`ck_scenarios_horizon`, FK `users.id`) | `test_viewer_readonly_and_scenario_crud`, E2E | **Verified** |
| **Celery Async Worker** | N/A | `backend/app/worker.py` (`recompute_forecast_task`, optional background worker) | N/A | Not executed in unit tests (0% cov) | **Documented (Optional)** |
