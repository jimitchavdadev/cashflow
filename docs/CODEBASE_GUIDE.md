# Codebase Guide — CashFlow: Business Liquidity Intelligence (F03)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Directory & File Inventory
Total tracked source/config files (excluding `node_modules`, `.next`, `.git`, build caches): **51**

```text
.dockerignore
.env.example
.gitignore
API.md
CHANGELOG.md
DATABASE.md
DECISIONS.md
DEPLOYMENT.md
DEVELOPMENT.md
PROJECT_STATUS.md
README.md
ROADMAP.md
SYSTEM_DESIGN.md
TESTING.md
docker-compose.yml
backend/.coverage
backend/Dockerfile
backend/pytest.ini
backend/requirements.txt
backend/test_cashflow.db
backend/app/__init__.py
backend/app/main.py
backend/app/worker.py
backend/app/api/__init__.py
backend/app/api/routes.py
backend/app/core/__init__.py
backend/app/core/config.py
backend/app/core/database.py
backend/app/core/security.py
backend/app/models/__init__.py
backend/app/models/cashflow.py
backend/app/schemas/__init__.py
backend/app/schemas/cashflow.py
backend/app/services/__init__.py
backend/app/services/categorizer.py
backend/app/services/forecast_engine.py
backend/app/services/seed_demo.py
backend/tests/test_cashflow.py
frontend/Dockerfile
frontend/app.vue
frontend/nuxt.config.ts
frontend/package-lock.json
frontend/package.json
frontend/playwright.config.ts
frontend/tsconfig.json
frontend/assets/css/main.css
frontend/components/ForecastChart.vue
frontend/components/InvoiceQueue.vue
frontend/components/WhatIfPlanner.vue
frontend/composables/useCashflowApi.ts
frontend/tests/e2e/cashflow.spec.ts
```

## 2. Entry Points & Key Files
- **Frontend entry/pages:**
- None detected in static file scan.
- **Test suites:**
- `backend/test_cashflow.db`
- `backend/tests/test_cashflow.py`
- `frontend/tests/e2e/cashflow.spec.ts`

## 3. Dependency Management
- **Backend packages:** PyJWT, celery, fastapi, httpx, pandas, prophet, psycopg[binary], pydantic, pydantic-settings, pytest, pytest-cov, redis, sqlalchemy, uvicorn[standard]
- **Frontend packages:** @playwright/test, @tailwindcss/vite, @types/node, nuxt, tailwindcss, typescript, vue, vue-router, vue-tsc
