# Code Quality Report

## 200-Line File Size Compliance
All 30 non-generated source, config, and test files under `backend/` and `frontend/` are strictly `<= 200` lines (`1,766` total lines):
- Largest frontend file: `frontend/app.vue` (`197` lines)
- Largest backend file: `backend/app/api/routes.py` (`171` lines)
- Largest service file: `backend/app/services/forecast_engine.py` (`134` lines)
- Largest test file: `backend/tests/test_cashflow.py` (`122` lines)

## Modularity & Concurrency Improvements
- Split scenario CRUD endpoints into `backend/app/api/scenarios.py` (`61` lines) to keep `routes.py` focused and under 200 lines.
- Extracted `_select_account_for_update` and `_sync_overdue_invoices` helpers in `routes.py` to eliminate duplicated account-selection logic and enforce `SELECT ... FOR UPDATE` row locking with `Decimal` balance arithmetic.
- Extracted `frontend/components/TransactionLedger.vue` (`81` lines) to keep `app.vue` under 200 lines.

## Static & Build Verification
- `NUXT_TELEMETRY_DISABLED=1 npm run typecheck`: Passed (`0` errors).
- `NUXT_TELEMETRY_DISABLED=1 npm run build`: Passed (`✨ Build complete!`).
- `pytest` (PostgreSQL 16): `6 passed`, `91%` coverage (`500` statements, `43` missed; `worker.py` is 12 statements at 0% as an optional Celery task).
