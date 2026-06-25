from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery_app.conf.update(
    task_track_started=True,
    task_time_limit=30 * 60,       # 30 mins max per task
    task_soft_time_limit=25 * 60,  # Soft limit to allow cleanup
    worker_prefetch_multiplier=1,  # Crucial for fair dispatch of long-running tasks
    task_acks_late=True,           # Acknowledge after task completes, not before
)

# Auto-discover tasks in the 'app.worker' module
celery_app.autodiscover_tasks(['app.worker'])