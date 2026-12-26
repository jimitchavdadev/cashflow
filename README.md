# CashFlow — Business Liquidity Intelligence

CashFlow helps small businesses anticipate cash shortfalls, track receivables and payables, categorize expenses, monitor late payments, record cash transactions, and run what-if payment planning scenarios.

## Quick Start
```bash
cp .env.example .env
docker compose up --build
```

Demo seeding is opt-in (`SEED_DEMO_ON_START=true` in development; defaults to `false`). When enabled, demo credentials (`DemoPass123!`) are created for `owner@cashflow.demo`, `finance@cashflow.demo`, and `viewer@cashflow.demo`.

In production (`ENVIRONMENT=production`), `JWT_SECRET` must be >= 32 characters and not a default placeholder.
