# System Design — CashFlow

```
Nuxt 3 + Vue 3 UI (:3103) ──► FastAPI (:8103) ──► PostgreSQL 16 (BankAccounts, Invoices, Transactions, Scenarios)
                                     │
                                     ├──► Prophet + Pandas Forecast Engine (Base / Optimistic / Stress)
                                     └──► Celery + Redis (:6383) (Async Forecast Refresh)
```
