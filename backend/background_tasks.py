"""Retry-safe scheduled jobs, executed with the Flask application context."""
from datetime import datetime
from zoneinfo import ZoneInfo

from celery_app import celery
from tasks import run_billing, run_schedule


@celery.task(
    name="milkroute.generate_daily_schedule",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
    max_retries=5,
)
def generate_daily_schedule():
    return run_schedule(None)


@celery.task(
    name="milkroute.generate_monthly_bills",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=900,
    retry_jitter=True,
    max_retries=5,
)
def generate_monthly_bills():
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    year, month = today.year, today.month - 1
    if month == 0:
        month, year = 12, year - 1
    return {"month": month, "year": year, "bills_created": run_billing(month, year)}
