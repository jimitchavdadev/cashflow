# Testing Strategy & Evidence — CashFlow

- **Pytest (PostgreSQL 16)**: `6 passed`, **91%** coverage (`500` statements). Covers health check, per-user PBKDF2 salts, production JWT guard, auth errors & inactive user check, viewer RBAC (including scenario save block), scenario CRUD & validation, idempotent invoice settlement & balance updates, transactions validation & account targeting, and forecast math (no sign-inversion, issued AR not scaled).
- **Frontend Build**: `nuxt typecheck` and `nuxt build` exited `0`.
- **Playwright E2E**: `2 passed` against live FastAPI + PostgreSQL 16 + Nuxt 3 Nitro server (`1280x800`, `768x1024`, `375x812`, zero console/page errors).
