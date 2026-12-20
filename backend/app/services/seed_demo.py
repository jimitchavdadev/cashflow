from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.models.cashflow import BankAccount, CashTransaction, Invoice, UserAccount
from app.services.categorizer import categorize_text


def seed_demo_cashflow(db: Session) -> None:
    users = [
        ("owner@cashflow.demo", "Jordan Mercer", "OWNER"),
        ("finance@cashflow.demo", "Claire Dubois", "FINANCE_MANAGER"),
        ("viewer@cashflow.demo", "Liam Brooks", "VIEWER"),
    ]
    for email, name, role in users:
        if not db.query(UserAccount).filter_by(email=email).first():
            db.add(UserAccount(email=email, full_name=name, role=role, password_hash=hash_password("DemoPass123!")))
    db.commit()

    if db.query(BankAccount).count() > 0:
        return

    db.add_all([
        BankAccount(name="Operating Checking", institution="Mercury Demo Bank", current_balance=48500.00, minimum_buffer=20000.00, is_demo=True),
        BankAccount(name="Tax & Payroll Reserve", institution="Mercury Demo Bank", current_balance=14000.00, minimum_buffer=5000.00, is_demo=True),
    ])

    today = date.today()
    history = []
    for days_ago in range(28, 0, -2):
        d = today - timedelta(days=days_ago)
        history.append(CashTransaction(tx_date=d, description="Stripe Subscription Payout", amount=2900.00, category="CUSTOMER_REVENUE", is_demo=True))
        history.append(CashTransaction(tx_date=d, description="AWS Cloud Infrastructure", amount=-640.00, category="SOFTWARE_CLOUD", is_demo=True))
    history.append(CashTransaction(tx_date=today - timedelta(days=5), description="Gusto Biweekly Payroll", amount=-18400.00, category="PAYROLL", is_demo=True))
    history.append(CashTransaction(tx_date=today - timedelta(days=10), description="Office Lease Payment", amount=-4200.00, category="FACILITIES", is_demo=True))
    db.add_all(history)

    invoices = [
        Invoice(direction="RECEIVABLE", counterparty="Apex Logistics (Overdue)", category="CUSTOMER_REVENUE", amount=14200.00, due_date=today - timedelta(days=9), status="OVERDUE", is_demo=True),
        Invoice(direction="RECEIVABLE", counterparty="Beacon Health Systems", category="CUSTOMER_REVENUE", amount=19500.00, due_date=today + timedelta(days=12), status="PENDING", is_demo=True),
        Invoice(direction="PAYABLE", counterparty="Gusto Payroll Cycle", category=categorize_text("Gusto Payroll", -1), amount=26500.00, due_date=today + timedelta(days=6), status="PENDING", is_demo=True),
        Invoice(direction="PAYABLE", counterparty="Regional Warehouse Lease", category="FACILITIES", amount=8400.00, due_date=today + timedelta(days=9), status="PENDING", is_demo=True),
        Invoice(direction="PAYABLE", counterparty="Cloud & SaaS Vendors", category="SOFTWARE_CLOUD", amount=5900.00, due_date=today + timedelta(days=15), status="PENDING", is_demo=True),
    ]
    db.add_all(invoices)
    db.commit()
