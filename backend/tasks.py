from celery import Celery
from config import Config

celery = Celery("milk_dairy", broker=Config.REDIS_URL, backend=Config.REDIS_URL)
celery.conf.update(task_serializer="json", accept_content=["json"], result_serializer="json", timezone="UTC", enable_utc=True)

@celery.task(name="tasks.generate_nightly_schedule")
def generate_nightly_schedule():
    # Scheduling rules are intentionally not guessed in the absence of the report.
    return {"status": "not_configured"}
