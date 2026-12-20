# Database and Data Model — CashFlow: Business Liquidity Intelligence (F03)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Database Technology
- Infrastructure images: postgres:16-alpine, redis:7-alpine

## 2. Detected Entities / Tables
- `users`
- `bank_accounts`
- `invoices`
- `cash_transactions`
- `what_if_scenarios`

## 3. Entity Relationship Diagram
```mermaid
erDiagram
    users {
        int id PK
    }
    bank_accounts {
        int id PK
    }
    invoices {
        int id PK
    }
    cash_transactions {
        int id PK
    }
    what_if_scenarios {
        int id PK
    }
```

## 4. Migrations & Seed Data
- Schema creation and seed data are executed during service startup or via project migration commands documented in `DEVELOPMENT_AND_SETUP.md`.
