from celery import Celery

from gap.config import settings

celery_app = Celery(
    "gap_analysis",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_time_limit=600,
    task_soft_time_limit=540,
    include=["gap.tasks.analysis"],
)
