"""One-shot local maintenance commands and shared functions used by Celery jobs."""
import argparse
from datetime import date, timedelta

from app import create_app
from extensions import db
from models import User
from routes.billing import generate_bill
from services.delivery import business_today, expire_missed_deliveries, generate_schedule


def run_schedule(day):
    target_day = date.fromisoformat(day) if day else business_today() + timedelta(days=1)
    app = create_app()
    with app.app_context():
        expired = expire_missed_deliveries(target_day)
        generated = generate_schedule(target_day)
        return {"date": target_day.isoformat(), "expired": expired, "generated": generated}


def run_billing(month, year):
    app = create_app()
    with app.app_context():
        count = 0
        for customer in User.query.filter_by(role="CUSTOMER", is_active=True).order_by(User.user_id):
            count += bool(generate_bill(customer, month, year))
        db.session.commit()
        return count


def main():
    parser = argparse.ArgumentParser(description="Run Milkroute one-shot schedule or billing jobs.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    schedule_parser = subparsers.add_parser("schedule", help="Generate an idempotent daily delivery schedule.")
    schedule_parser.add_argument("--date", help="Business date in YYYY-MM-DD form; defaults to tomorrow.")
    billing_parser = subparsers.add_parser("billing", help="Generate idempotent monthly customer bills.")
    billing_parser.add_argument("--month", type=int, required=True)
    billing_parser.add_argument("--year", type=int, required=True)
    args = parser.parse_args()

    if args.command == "schedule":
        print(run_schedule(args.date))
        return
    if not 1 <= args.month <= 12 or not 2000 <= args.year <= 9998:
        parser.error("month must be 1–12 and year must be between 2000 and 9998")
    print({"bills_created": run_billing(args.month, args.year)})


if __name__ == "__main__":
    main()
