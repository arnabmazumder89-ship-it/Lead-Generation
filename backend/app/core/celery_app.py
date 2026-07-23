"""Celery configuration for background task processing."""
from celery import Celery
from celery.signals import worker_process_init
from .config import settings

# Create Celery app
celery_app = Celery(
    "lead_generation",
    broker=getattr(settings, 'CELERY_BROKER_URL', 'redis://localhost:6379/1'),
    backend=getattr(settings, 'CELERY_RESULT_BACKEND', 'redis://localhost:6379/1'),
)

# Celery configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes max
    task_soft_time_limit=25 * 60,  # 25 minutes soft limit
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
)

# Task routing
celery_app.conf.task_routes = {
    'app.tasks.scraper.*': {'queue': 'scrapers'},
    'app.tasks.ai.*': {'queue': 'ai'},
    'app.tasks.analytics.*': {'queue': 'analytics'},
}

# Auto-discover tasks
celery_app.autodiscover_tasks(['app.tasks'])


@worker_process_init.connect
def _reset_db_pool(**_kwargs):
    """Give each prefork child its own connections.

    SQLAlchemy pools are not fork-safe: children inherit the parent's sockets
    and two processes writing to one connection desync the wire protocol
    (`SSL error: decryption failed`, `server closed the connection
    unexpectedly`). close=False drops the pooled connections without sending
    a close on the parent's behalf.
    """
    from ..database.session import engine

    engine.dispose(close=False)
