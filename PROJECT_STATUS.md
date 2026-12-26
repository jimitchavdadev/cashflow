# Project Status — CashFlow

**Branch**: `audit/remediation` (remediated `v1.0.0` baseline).
**Verified**:
- Pytest (PostgreSQL 16): `6 passed`, **91%** coverage (`500` statements).
- Frontend: `nuxt typecheck` and `nuxt build` exited `0`.
- Playwright E2E (Chromium, live PostgreSQL 16 + FastAPI + Nuxt 3): `2 passed` (desktop `1280x800`, tablet `768x1024`, mobile `375x812`).
