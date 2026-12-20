# Development and Setup — CashFlow: Business Liquidity Intelligence (F03)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Environment Variables (`.env.example`)
- `DATABASE_URL`
- `REDIS_URL`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `JWT_SECRET`
- `CORS_ORIGINS`
- `NUXT_PUBLIC_API_BASE`

## 2. Setup Instructions (from `README.md`)
# CashFlow — Business Liquidity Intelligence

CashFlow helps small businesses anticipate cash shortfalls, track receivables and payables, categorize expenses, monitor late payments, and run what-if payment planning scenarios.

## Quick Start
```bash
cp .env.example .env
docker compose up --build
```
Demo credentials (`DemoPass123!`): `owner@cashflow.demo`, `finance@cashflow.demo`, `viewer@cashflow.demo`.

