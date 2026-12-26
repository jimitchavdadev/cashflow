# E2E Test Report

**Runner:** Playwright `1.50.1` (Chromium)  
**Target Stack:** Live FastAPI (`127.0.0.1:28103`) + PostgreSQL 16 (`127.0.0.1:25103`) + Nuxt 3 Nitro (`127.0.0.1:29103`)

## Baseline vs. Remediated
- **Baseline:** 1 test (`3.6s`), happy-path only; never clicked `Settle`, never checked `VIEWER` RBAC, never tested invalid login, transactions, or responsive viewports.
- **Remediated:** **2 passed (`4.1s`)**, **0 failures**, **0 console errors**, **0 page errors**.

## Verified E2E Scenarios (`frontend/tests/e2e/cashflow.spec.ts`)
1. **Invalid Login & Enter Submit:** Entering invalid password and pressing `Enter` displays `"Invalid credentials"` alert.
2. **RBAC Enforcement (`VIEWER`):** `VIEWER` signs in, sees dashboard, cannot see invoice/transaction/scenario-save controls, runs unsaved simulation, and signs out.
3. **Forecast, Shortfall & Scenario CRUD (`FINANCE`):** Verifies demo badge, bank account balances, late-payment alerts, SVG forecast chart, runs simulation with `$35,000` extra spend + `"E2E Stress Case"`, verifies shortfall warning and saved scenario chip, deletes scenario.
4. **Transaction Ledger:** Records `"E2E Stripe Batch"` (`$1,000`) and verifies it renders in the ledger.
5. **Invoice Create, Settle & Reload Persistence:** Creates `"E2E Retainer Client"` (`$3,400`), clicks `Settle`, verifies `"Settled: E2E Retainer Client"`, reloads page (`page.reload()`), and confirms updated balance `$66,900` persists from PostgreSQL.
6. **Responsive Viewports:** Verified `scrollWidth <= innerWidth` at `1280x800` (desktop), `768x1024` (tablet), and `375x812` (mobile).
7. **Sign Out:** Clears session and returns to login screen.
