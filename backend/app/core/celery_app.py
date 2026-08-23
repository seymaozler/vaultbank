from celery import Celery

from backend.app.core.config import settings

celery_app = Celery(
    "worker",
    broker=settings.RABBITMQ_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["application/json"],
    task_track_started=True,
    result_expires=3600,
    task_time_limit=5 * 60,
    task_soft_time_limit=5 * 60,
    # Reliability: don't ack a task until it has actually finished, so a
    # worker that dies mid-task doesn't silently lose it.
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # Fair dispatch: each worker takes one task at a time instead of
    # pre-fetching several, so a slow task doesn't starve idle workers.
    worker_prefetch_multiplier=1,
    task_default_retry_delay=300,
    task_max_retries=3,
    # Two separate queues so a slow ML task can never delay a quick
    # email task — they can be routed to different workers.
    task_default_queue="vaultbank_tasks",
    task_create_missing_queues=True,
    # Restart worker processes periodically as a guard against slow
    # memory leaks accumulating over thousands of tasks.
    worker_max_tasks_per_child=1000,
)

# related_name defaults to "tasks" — autodiscover_tasks looks, inside each
# package listed below, for a module/subpackage with that name. We pass
# "backend.app.core" (not "...core.tasks" directly) so it finds and imports
# everything under backend/app/core/tasks/ (email.py, and later
# statement.py, image_upload.py, ml.py).
celery_app.autodiscover_tasks(
    packages=["backend.app.core"],
    force=True,
)