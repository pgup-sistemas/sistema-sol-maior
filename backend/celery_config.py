"""Celery configuration for SolMaior backend."""

import os
from celery.schedules import crontab

# Broker and Result Backend
broker_url = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
result_backend = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')

# Task settings
task_serializer = 'json'
result_serializer = 'json'
accept_content = ['json']
timezone = 'America/Sao_Paulo'
enable_utc = True

# Task execution settings
task_track_started = True
task_time_limit = 30 * 60  # 30 minutes
task_soft_time_limit = 25 * 60  # 25 minutes

# Worker settings
worker_max_tasks_per_child = 100
worker_prefetch_multiplier = 1

# Beat settings
beat_schedule = {
    'expire_old_recital_waitlist_entries': {
        'task': 'solmaior_backend.services.background_tasks.expire_old_recital_waitlist_entries',
        'schedule': crontab(hour=0, minute=0),  # Run daily at midnight
    },
    'process_recital_capacity_notifications': {
        'task': 'solmaior_backend.services.background_tasks.process_recital_capacity_notifications',
        'schedule': 3600.0,  # Run every hour
    },
    'send_recital_reminders': {
        'task': 'solmaior_backend.services.background_tasks.send_recital_reminders',
        'schedule': 1800.0,  # Run every 30 minutes
    },
}

# Logging
worker_log_format = "[%(asctime)s: %(levelname)s/%(processName)s] %(message)s"
worker_task_log_format = "[%(asctime)s: %(levelname)s/%(processName)s] [%(task_name)s(%(task_id)s)] %(message)s"
