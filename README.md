# CashFlow — Business Liquidity Intelligence Platform

CashFlow is a full-stack SMB treasury and cash-flow forecasting platform combining Prophet time-series forecasting, AR/AP invoice settlement, multi-account ledger tracking, what-if stress testing, and RBAC-protected planning.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![Prophet](https://img.shields.io/badge/Prophet-1.1-4B0082)
![Nuxt](https://img.shields.io/badge/Nuxt-3-00DC82?logo=nuxt.js&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)

---

## Table of Contents

1. [Problem Statement & Value Proposition](#1-problem-statement--value-proposition)
2. [Key Capabilities](#2-key-capabilities)
3. [Application Screenshots & Visual Verification](#3-application-screenshots--visual-verification)
4. [Technology Stack](#4-technology-stack)
5. [System Architecture](#5-system-architecture)
6. [Major Workflows](#6-major-workflows)
7. [Database & Data Model](#7-database--data-model)
8. [API Overview](#8-api-overview)
9. [Authentication & Security](#9-authentication--security)
10. [Project Directory Structure](#10-project-directory-structure)
11. [Local Setup & Running the Application](#11-local-setup--running-the-application)
12. [Automated Testing & Verification Results](#12-automated-testing--verification-results)
13. [Deployment Notes](#13-deployment-notes)
14. [Limitations & Known Issues](#14-limitations--known-issues)
15. [Development Roadmap](#15-development-roadmap)
16. [Documentation Index](#16-documentation-index)
17. [Contributing](#17-contributing)

---

## 1. Problem Statement & Value Proposition

Small and mid-sized businesses often rely on static spreadsheets that miss intra-month cash troughs, fail to separate receivables/payables from operating cash, and cannot simulate hiring or spend shocks.

CashFlow addresses this by:
- Fitting **Prophet time-series forecasts** on calendar-padded daily net cash flows aligned to `today`.
- Generating **baseline, optimistic, and stress** 30–90 day liquidity trajectories with shortfall alerts.
- Providing **atomic AR/AP invoice settlement** (`SELECT ... FOR UPDATE`) that updates `BankAccount` balances and writes `CashTransaction` ledger entries in one transaction.
- Enabling **saved What-If scenarios** with RBAC enforcement (`OWNER`, `FINANCE`, `VIEWER`).

---

## 2. Key Capabilities

| Capability | Implementation Summary |
|---|---|
| **Prophet Cash Forecasting** | Pads missing calendar days, aligns horizon to `today`, computes baseline, optimistic, and stress bands (sign-correct for negative net cash flow). |
| **What-If Scenario Planner** | Simulates revenue growth, extra monthly spend, and minimum cash buffer; `OWNER`/`FINANCE` can save/load/delete scenarios (`403` for `VIEWER`). |
| **Atomic Invoice Settlement** | `POST /api/v1/invoices/{id}/settle` locks invoice & primary `BankAccount` with `FOR UPDATE`, prevents double-settlement, and logs `CashTransaction` on `date.today()`. |
| **Transaction Ledger** | `GET/POST /api/v1/transactions` with finite non-zero `Decimal` validation and real-time account balance updates. |
| **Late-Payment Alerts** | Automatically flags overdue receivables/payables and surfaces actionable warnings. |
| **RBAC & Auth** | Per-user salted `PBKDF2-HMAC-SHA256` passwords, HS256 JWT verified against active DB users, and sliding-window login rate limiting. |

---

## 3. Application Screenshots & Visual Verification

All screenshots below were captured from the live application running against PostgreSQL 16, Redis 7, FastAPI/Uvicorn, and the Nuxt 3 Nitro server.

### Sign-In Screen (`docs/assets/screenshots/login.png`)
![CashFlow Sign-In](docs/assets/screenshots/login.png)

### Treasury Overview & Prophet Forecast (`docs/assets/screenshots/dashboard.png`)
![CashFlow Dashboard](docs/assets/screenshots/dashboard.png)

### Shortfall Simulation, Invoice Creation & Settlement (`docs/assets/screenshots/workflow-completed.png`)
![CashFlow Workflow Completed](docs/assets/screenshots/workflow-completed.png)

### Responsive Mobile Layout — `375x812` (`docs/assets/screenshots/mobile-dashboard.png`)
![CashFlow Mobile](docs/assets/screenshots/mobile-dashboard.png)

| Screenshot | What It Demonstrates | Verification Reference |
|---|---|---|
| `docs/assets/screenshots/login.png` | Sign-in gate with Enter-key form submit & RBAC role access | `cashflow.spec.ts` test 1 |
| `docs/assets/screenshots/dashboard.png` | Bank accounts (`Operating Checking`), Prophet chart, late-payment alerts, and ledger | `cashflow.spec.ts` test 2 |
| `docs/assets/screenshots/workflow-completed.png` | `Q1 Stress Test` shortfall warning + `Northwind Retainer` invoice settled (`$66,900` persisted) | `cashflow.spec.ts` test 2 |
| `docs/assets/screenshots/mobile-dashboard.png` | Responsive mobile layout at `375x812` with `0` horizontal overflow | `cashflow.spec.ts` test 2 |

---

## 4. Technology Stack

- **Backend**: Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2.0, `psycopg`, `PyJWT`, Celery 5 + Redis 7
- **Forecasting**: Facebook `prophet`, `pandas`, `numpy`
- **Database**: PostgreSQL 16 (`postgres:16-alpine`)
- **Frontend**: Nuxt 3 (Vue 3 SPA), TypeScript, Tailwind CSS v4
- **Testing**: Pytest, `pytest-cov`, `httpx`, Playwright (Chromium)

---

## 5. System Architecture

```mermaid
flowchart LR
    UI["Nuxt 3 / Vue 3 SPA"] -->|"REST + Bearer JWT"| API["FastAPI API (/api/v1)"]
    API --> Sec["security.py (PBKDF2 + JWT + Rate Limit)"]
    API --> Engine["forecast_engine.py (Prophet + Scenarios)"]
    API --> Routes["routes.py / scenarios.py"]
    Routes --> PG[("PostgreSQL 16")]
    Engine --> PG
    API -.->|"Optional async refresh"| Celery["Celery Worker + Redis 7"]
```

---

## 6. Major Workflows

1. **Authentication & RBAC**: Users authenticate via `POST /api/v1/auth/login`. `VIEWER` has read-only access and temporary simulation; `FINANCE` and `OWNER` can persist scenarios, record transactions, and settle invoices.
2. **Prophet Forecast & What-If Simulation**: `POST /api/v1/forecast/simulate` pads historical daily cash flows, runs Prophet, incorporates open AR/AP invoices, and computes optimistic/stress trajectories.
3. **Transaction & Invoice Settlement**: `POST /api/v1/transactions` and `POST /api/v1/invoices/{id}/settle` update `BankAccount.balance` atomically using `FOR UPDATE` row locks.

---

## 7. Database & Data Model

| Table | Purpose | Key Constraints |
|---|---|---|
| `users` | Auth accounts & roles (`OWNER`, `FINANCE`, `VIEWER`) | Unique `email`, per-user salted `pbkdf2_sha256` hash |
| `bank_accounts` | Business cash accounts | `balance` (`NUMERIC(14,2)`), `is_demo` |
| `cash_transactions` | Historical & settled cash inflows/outflows | `account_id` FK -> `bank_accounts.id`, `amount != 0` CHECK |
| `invoices` | AR/AP (`RECEIVABLE` / `PAYABLE`) queue | `status` (`PENDING`, `OVERDUE`, `PAID`), `amount > 0` CHECK |
| `what_if_scenarios` | Saved planner assumptions | `scenario_name` (`<= 120` chars), `created_by` FK |

---

## 8. API Overview

| Method & Path | Auth / Role | Purpose |
|---|---|---|
| `GET /api/v1/health` | Public | DB connectivity check (`200` ok / `503` degraded) |
| `POST /api/v1/auth/login` | Public (rate-limited) | Issue HS256 JWT |
| `GET /api/v1/overview` | Authenticated | Accounts, cash KPIs, runway, invoices, alerts, Prophet forecast |
| `GET/POST /api/v1/transactions` | Auth / `FINANCE`+ | List or record cash transactions |
| `GET/POST /api/v1/invoices` | Auth / `FINANCE`+ | List or create AR/AP invoices |
| `POST /api/v1/invoices/{id}/settle` | `FINANCE`, `OWNER` | Atomically settle invoice & update bank balance |
| `POST /api/v1/forecast/simulate` | Auth (`FINANCE`+ to save) | Run Prophet what-if simulation (optionally save) |
| `GET/DELETE /api/v1/scenarios` | Auth / `FINANCE`+ | List or delete saved what-if scenarios |

---

## 9. Authentication & Security

- **Password Hashing**: `PBKDF2-HMAC-SHA256` with per-user 16-byte random salt.
- **Production Guards**: `JWT_SECRET` (`>= 32` chars) required in production; `SEED_DEMO_ON_START` defaults to `false`.
- **RBAC & Rate Limiting**: `get_current_user` re-verifies active user and role in PostgreSQL; sliding-window login rate limiter enforces `429`.

---

## 10. Project Directory Structure

```text
cashflow/
├── backend/
│   ├── app/
│   │   ├── api/             # routes.py, scenarios.py
│   │   ├── core/            # config.py, security.py
│   │   ├── models/          # cashflow.py (SQLAlchemy ORM + CheckConstraints)
│   │   ├── schemas/         # cashflow.py (Pydantic v2)
│   │   ├── services/        # forecast_engine.py, seed_demo.py
│   │   ├── main.py
│   │   └── worker.py        # Celery task definition
│   └── tests/
├── frontend/
│   ├── app.vue
│   ├── components/          # ForecastChart, InvoiceQueue, TransactionLedger, WhatIfPlanner
│   ├── composables/         # useCashflowApi.ts
│   └── tests/e2e/cashflow.spec.ts
└── docs/                    # Architecture, DB, API, Security & 8 Audit Reports
```

---

## 11. Local Setup & Running the Application

```bash
cp .env.example .env
docker compose up --build
```
- Frontend: `http://localhost:3103` | Backend: `http://localhost:8103/api/v1`
- Demo credentials (`DemoPass123!` when `SEED_DEMO_ON_START=true`): `owner@cashflow.demo`, `finance@cashflow.demo`, `viewer@cashflow.demo`.

---

## 12. Automated Testing & Verification Results

| Verification Suite | Result | Scope |
|---|---|---|
| **Pytest (`backend/tests`)** | **6 passed, 0 failed (91% coverage)** | Health `200`/`503`, `401`/`403` RBAC, sign-correct Prophet math, atomic settlement, `422` validation, scenario CRUD |
| **Frontend Build** | **Passed (`0` errors)** | `nuxt typecheck` + `nuxt build` |
| **Playwright E2E (`cashflow.spec.ts`)** | **2 passed (4.1s)** | Invalid Enter login, `VIEWER` RBAC, shortfall warning, scenario delete, transaction + invoice settle, reload persistence (`$66,900`), 3 viewports |

---

## 13. Deployment Notes

- Set `SEED_DEMO_ON_START=false`, a strong `JWT_SECRET` (`>= 32` chars), explicit `CORS_ORIGINS`, and managed PostgreSQL 16 + Redis 7.

---

## 14. Limitations & Known Issues

- **Optional Celery Worker**: `worker.py` defines `recompute_forecast_task`, while API routes compute Prophet forecasts synchronously for immediate UI feedback.
- **Schema Management**: Uses `Base.metadata.create_all` rather than Alembic migrations.
- **SPA Token Storage**: JWT stored in `localStorage`.

---

## 15. Development Roadmap

- Add Alembic migrations and async Celery forecast caching for large multi-year ledgers.
- Add multi-currency bank accounts and CSV bank import.

---

## 16. Documentation Index

- [AUDIT_REPORT.md](docs/AUDIT_REPORT.md) | [FINAL_QUALITY_REPORT.md](docs/FINAL_QUALITY_REPORT.md)
- [FEATURE_VERIFICATION_MATRIX.md](docs/FEATURE_VERIFICATION_MATRIX.md) | [DEFECT_REGISTER.md](docs/DEFECT_REGISTER.md)
- [SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md) | [CODE_QUALITY_REPORT.md](docs/CODE_QUALITY_REPORT.md)
- [E2E_TEST_REPORT.md](docs/E2E_TEST_REPORT.md) | [REMEDIATION_REPORT.md](docs/REMEDIATION_REPORT.md)
- [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) | [DATABASE_AND_DATA_MODEL.md](docs/DATABASE_AND_DATA_MODEL.md) | [API_AND_INTEGRATIONS.md](docs/API_AND_INTEGRATIONS.md)

---

## 17. Contributing

1. Branch from `audit/remediation` or `dev`.
2. Keep non-generated source files `<= 200` lines.
3. Run `pytest`, `nuxt typecheck && nuxt build`, and Playwright E2E before opening a pull request.

## License

Copyright 2026 Jimit Chavda. Licensed under the [Apache License, Version 2.0](LICENSE).
