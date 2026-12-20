# Deployment Guide — CashFlow

- `backend/Dockerfile`: Python 3.12 non-root Uvicorn runtime on port 8000.
- `frontend/Dockerfile`: Node 22 Nuxt 3 `.output/server/index.mjs` runtime on port 3000.
- Production requires `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`, and `SEED_DEMO_ON_START=false`.
