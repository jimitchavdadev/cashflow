# API Reference — CashFlow

Base URL: `/api/v1` (JWT Bearer auth).

- `GET /health` — Service & DB check.
- `POST /auth/login` & `GET /auth/me` — Session management.
- `GET /overview` — Cash position, AR/AP totals, runway, late alerts, and expense breakdown.
- `GET / POST /invoices` & `POST /invoices/{id}/mark-paid` — AR/AP scheduling and settlement.
- `GET / POST /transactions` — Historical cash feed with automated expense categorization.
- `POST /forecast/simulate` — Prophet + Pandas 3-scenario projection & shortfall detection.
