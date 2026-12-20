# Database Schema — CashFlow

- `users`: RBAC (`OWNER`, `FINANCE_MANAGER`, `VIEWER`).
- `bank_accounts`: Operating and reserve accounts with `current_balance` and `minimum_buffer`.
- `invoices`: `RECEIVABLE` and `PAYABLE` obligations (`PENDING`, `OVERDUE`, `PAID`).
- `cash_transactions`: Historical cash movements with auto-assigned `category`.
- `what_if_scenarios`: Saved simulation parameters (`receivable_delay_days`, `payable_deferral_days`, `revenue_growth_pct`, `extra_expense_monthly`).
