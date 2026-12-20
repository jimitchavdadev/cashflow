# Testing Strategy & Evidence — CashFlow

- **Pytest (PostgreSQL 16)**: `3 passed`, **86%** coverage (`360` statements). Covers expense categorization, late-payment alerts, viewer RBAC, what-if shortfall simulation, and invoice settlement balance updates.
- **Frontend Build**: `nuxt typecheck` and `nuxt build` exited `0`.
- **Playwright E2E**: `1 passed` against live FastAPI + PostgreSQL 16 + Nuxt 3 Nitro server.
