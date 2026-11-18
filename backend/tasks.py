"""One-shot Render Shell/local commands; no external worker or broker needed.

Examples from the backend directory:
    python tasks.py schedule --date 2026-11-20
    python tasks.py billing --month 10 --year 2026
"""
import argparse
from datetime import date, timedelta

from app import create_app
from extensions import db
from models import User
from routes.billing import generate_bill
from services.delivery import business_today, expire_missed_deliveries, generate_schedule


def run_schedule(raw_date=None):
    target = date.fromisoformat(raw_date) if raw_date else business_today() + timedelta(days=1)
    app = create_app()
    with app.app_context():
        expired = expire_missed_deliveries(target)
        created = generate_schedule(target)
        return {"date": target.isoformat(), "expired": expired, "created": created}


def run_billing(month, year):
    app = create_app()
    with app.app_context():
        created = 0
        users = User.query.filter_by(role="CUSTOMER", is_active=True).order_by(User.user_id)
        for user in users:
            created += bool(generate_bill(user, month, year))
        db.session.commit()
        return created


def main():
    parser = argparse.ArgumentParser(description="Run Milkroute maintenance tasks once.")
    sub = parser.add_subparsers(dest="command", required=True)
    schedule = sub.add_parser("schedule", help="Generate an idempotent delivery schedule.")
    schedule.add_argument("--date", help="Asia/Kolkata business date in YYYY-MM-DD format; default tomorrow.")
    billing = sub.add_parser("billing", help="Create missing monthly customer invoices.")
    billing.add_argument("--month", type=int, required=True)
    billing.add_argument("--year", type=int, required=True)
    args = parser.parse_args()

    if args.command == "schedule":
        try:
            print(run_schedule(args.date))
        except ValueError:
            parser.error("--date must use YYYY-MM-DD")
        return
    if not 1 <= args.month <= 12 or not 2000 <= args.year <= 9998:
        parser.error("month must be 1–12 and year must be between 2000 and 9998")
    print({"bills_created": run_billing(args.month, args.year)})


if __name__ == "__main__":
    main()
