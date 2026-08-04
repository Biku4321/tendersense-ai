from celery import Celery
from app.config import settings

celery_app = Celery(
    "tendersense",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.evaluation_tasks"],
)

celery_app.conf.update(
    result_expires=3600,

    task_time_limit=600,
    task_soft_time_limit=540,

    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    timezone="UTC",

    worker_concurrency=4,

)