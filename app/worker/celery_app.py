from celery import Celery

from app.config import settings

celery = Celery(
    "webhook_engine",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "cleanup-stale-attempts": {
            "task": "app.worker.tasks.cleanup_stale_attempts",
            "schedule": 300.0,  # every 5 minutes
        },
    },
)

celery.autodiscover_tasks(["app.worker"])
