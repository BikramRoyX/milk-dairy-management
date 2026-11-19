"""Celery worker/beat configuration for recurring dairy business jobs.

Run a single scheduler/worker process with:
    celery -A celery_app:celery worker --beat --loglevel=INFO --concurrency=1

Set CELERY_ENABLED=true and REDIS_URL before starting it. Schedule and billing
jobs are idempotent at the database layer and safe to retry after worker failure.
"""
import os

from celery import Celery
from celery.schedules import crontab


celery = Celery(
    "milkroute",
    broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    include=["background_tasks"],
)
celery.conf.update(
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "milkroute-generate-tomorrow-deliveries": {
            "task": "milkroute.generate_daily_schedule",
            "schedule": crontab(hour=22, minute=0),
        },
        "milkroute-generate-previous-month-bills": {
            "task": "milkroute.generate_monthly_bills",
            "schedule": crontab(day_of_month=1, hour=1, minute=15),
        },
    },
)


if __name__ == "__main__":
    celery.start()
