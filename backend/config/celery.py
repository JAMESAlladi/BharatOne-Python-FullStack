"""
BharatOne - Celery Configuration.

Distributed background task processing for
the enterprise digital services platform.

Planned background services:
    - Email notifications
    - Order processing
    - Payment verification
    - Report generation
    - AI recommendation processing
    - Scheduled database maintenance
"""

import os

from celery import Celery


# Configure Django settings
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)


# Initialize Celery application
app = Celery("bharatone")


# Load Celery settings from Django
app.config_from_object(
    "django.conf:settings",
    namespace="CELERY"
)


# Automatically discover application tasks
app.autodiscover_tasks()


# Background task configuration
app.conf.update(
    task_track_started=True,
    task_time_limit=1800,
    task_soft_time_limit=1500,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
)


# Debug task
@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Verify Celery worker configuration."""

    print(f"Request: {self.request!r}")


# Sample background task
@app.task
def system_health_task():
    """Return basic Celery worker status."""

    return {
        "project": "BharatOne",
        "service": "Celery Worker",
        "status": "healthy"
    }
