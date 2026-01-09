"""
Celery configuration for RepoRecruit project.
"""

import os

from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('reporecruit')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Configure periodic tasks (Celery Beat)
app.conf.beat_schedule = {
    # Retrain ML model weekly (Sunday at 2 AM)
    'retrain-ml-model-weekly': {
        'task': 'apps.repositories.tasks.retrain_quality_model',
        'schedule': crontab(hour=2, minute=0, day_of_week='sunday'),
    },
    # Clean up expired tokens daily
    'cleanup-expired-tokens-daily': {
        'task': 'apps.users.tasks.cleanup_expired_tokens',
        'schedule': crontab(hour=3, minute=0),
    },
    # Send weekly match summary emails (Monday at 9 AM)
    'send-weekly-match-summary': {
        'task': 'apps.notifications.tasks.send_weekly_match_summary',
        'schedule': crontab(hour=9, minute=0, day_of_week='monday'),
    },
    # Send batched digest notifications (hourly)
    'send-batched-digests': {
        'task': 'apps.notifications.tasks.send_batched_digests',
        'schedule': crontab(minute=0),  # Every hour at minute 0
    },
    # Cleanup old notifications (daily at 4 AM)
    'cleanup-old-notifications': {
        'task': 'apps.notifications.tasks.cleanup_old_notifications',
        'schedule': crontab(hour=4, minute=0),
    },
}

# Task routing (disabled - all tasks use default queue for simplicity)
# To enable priority queues, uncomment below and run workers with: -Q high_priority,default,low_priority
# app.conf.task_routes = {
#     'apps.repositories.tasks.analyze_developer_profile': {'queue': 'high_priority'},
#     'apps.matching.tasks.calculate_matches_for_job': {'queue': 'default'},
#     'apps.notifications.tasks.*': {'queue': 'low_priority'},
# }
