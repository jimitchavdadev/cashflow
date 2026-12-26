# Security Audit

## Findings & Mitigations
1. **Password Hashing (`backend/app/core/security.py`):**
   - *Before:* Static global salt `b"cashflow-v1"` with PBKDF2-HMAC-SHA256.
   - *After:* Per-user random 16-byte salt (`os.urandom(16)`) stored as `pbkdf2_sha256$120000$<salt_hex>$<hash_hex>`, verified with `hmac.compare_digest`.
2. **JWT Secret & Demo Seeding (`backend/app/core/config.py`):**
   - *Before:* Hardcoded fallback `"cashflow-dev-jwt-secret-minimum-32-bytes"` and `seed_demo_on_start=True` by default.
   - *After:* `ENVIRONMENT=production` enforces `JWT_SECRET >= 32` chars and rejects known dev defaults; dev/test generates an ephemeral random secret if unset; `seed_demo_on_start` defaults to `False`.
3. **RBAC & Session Integrity (`backend/app/core/security.py`, `backend/app/api/scenarios.py`):**
   - *Before:* `VIEWER` could persist `WhatIfScenario` rows via `POST /forecast/simulate`; `get_current_user` trusted JWT claims without DB lookup.
   - *After:* `POST /forecast/simulate` with `scenario_name` rejects `VIEWER` with `403`; `get_current_user` verifies `UserAccount` existence and `is_active` in PostgreSQL on every request.
4. **Brute-Force Protection & CORS (`backend/app/core/security.py`, `backend/app/main.py`):**
   - Added thread-safe sliding-window rate limiter on `/auth/login` (15 attempts / 60s per IP+email).
   - Restricted `CORSMiddleware` to `GET, POST, DELETE, OPTIONS` and `Authorization, Content-Type`.
5. **Remaining Accepted Trade-offs:**
   - JWT is stored in `localStorage` (`useCashflowApi.ts`) for SPA simplicity; no `v-html` or `innerHTML` sinks exist in the frontend.
