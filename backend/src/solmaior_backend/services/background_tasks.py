"""Background task management for automated processes."""

import os
import threading
import time
from datetime import datetime, timedelta
from typing import Callable, Optional

from flask import current_app

from solmaior_backend.extensions import db
from solmaior_backend.services.renewal_service import RenewalService
from solmaior_backend.tasks.recitals import (
    expire_old_recital_waitlist_entries,
    process_recital_capacity_notifications,
    send_recital_reminders,
)


class BackgroundTaskManager:
    """Manages background tasks for the application."""

    def __init__(self, app=None):
        self.tasks = {}
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.app = app

    def start(self):
        """Start the background task manager."""
        if self.running:
            return

        self.running = True
        self.thread = threading.Thread(target=self._run_tasks, daemon=True)
        self.thread.start()
        current_app.logger.info("Background task manager started")

    def stop(self):
        """Stop the background task manager."""
        self.running = False
        if self.thread and self.thread is not threading.current_thread():
            self.thread.join(timeout=5)
        current_app.logger.info("Background task manager stopped")

    def add_task(self, name: str, func: Callable, interval_seconds: int):
        """Add a recurring task."""
        self.tasks[name] = {
            'func': func,
            'interval': interval_seconds,
            'last_run': None,
        }
        current_app.logger.info(f"Added background task: {name} (every {interval_seconds}s)")

    def _run_tasks(self):
        """Main loop for running tasks."""
        while self.running:
            try:
                now = datetime.utcnow()

                for name, task in self.tasks.items():
                    if task['last_run'] is None or \
                        (now - task['last_run']).total_seconds() >= task['interval']:

                        try:
                            # Create application context for database operations
                            if self.app:
                                with self.app.app_context():
                                    current_app.logger.info(f"Starting background task: {name}")
                                    task['func']()
                                    task['last_run'] = now
                                    current_app.logger.info(f"Executed background task: {name}")
                            else:
                                task['func']()
                                task['last_run'] = now
                                print(f"Executed background task: {name}")

                        except Exception as e:
                            current_app.logger.error(f"Error in background task {name}: {e}", exc_info=True)

            except Exception as e:
                current_app.logger.error(f"Error in background task loop: {e}", exc_info=True)

            # Sleep for 60 seconds between checks
            time.sleep(60)


# Global task manager instance
task_manager = BackgroundTaskManager()


def init_background_tasks(app):
    """Initialize background tasks for the application."""
    if os.getenv("DISABLE_BACKGROUND_TASKS", "0").lower() in {"1", "true", "yes"}:
        app.logger.info("Background tasks disabled via DISABLE_BACKGROUND_TASKS flag")
        return

    global task_manager
    task_manager = BackgroundTaskManager(app)

    with app.app_context():
        # Add renewal-related tasks
        task_manager.add_task(
            'process_expired_renewals',
            process_expired_renewals_task,
            3600  # Run every hour
        )

        task_manager.add_task(
            'send_automated_reminders',
            send_automated_reminders_task,
            1800  # Run every 30 minutes
        )

        # Add recital-related tasks
        task_manager.add_task(
            'expire_old_recital_waitlist_entries',
            expire_old_recital_waitlist_entries_task,
            86400  # Run daily
        )

        task_manager.add_task(
            'process_recital_capacity_notifications',
            process_recital_capacity_notifications_task,
            3600  # Run every hour
        )

        task_manager.add_task(
            'send_recital_reminders',
            send_recital_reminders_task,
            1800  # Run every 30 minutes
        )

        # Start the task manager
        task_manager.start()

    # Register cleanup on app teardown
    @app.teardown_appcontext
    def cleanup_background_tasks(exception=None):
        task_manager.stop()


def process_expired_renewals_task():
    """Task to process expired renewals for all tenants."""
    try:
        current_app.logger.info("Starting process_expired_renewals_task")
        from solmaior_backend.db.models.core import School
        from solmaior_backend.core.context import set_school_context

        # Get all active schools
        schools = db.session.execute(
            db.select(School).where(School.is_active == True)
        ).scalars().all()

        total_expired = 0
        for school in schools:
            try:
                # Set tenant context for this school
                set_school_context(str(school.id), school.tenant_code)
                service = RenewalService(db.session)
                expired = service.process_expired_renewals()
                total_expired += len(expired) if expired else 0
            except Exception as e:
                current_app.logger.error(f"Error processing expired renewals for school {school.id}: {e}", exc_info=True)
            finally:
                # Clear context
                from solmaior_backend.core.context import clear_context
                clear_context()

        current_app.logger.info(f"Processed {total_expired} expired renewals across all tenants")

    except Exception as e:
        current_app.logger.error(f"Error in process_expired_renewals_task: {e}", exc_info=True)


def send_automated_reminders_task():
    """Task to send automated reminders for all tenants."""
    try:
        current_app.logger.info("Starting send_automated_reminders_task")
        from solmaior_backend.db.models.core import School
        from solmaior_backend.core.context import set_school_context

        # Get all active schools
        schools = db.session.execute(
            db.select(School).where(School.is_active == True)
        ).scalars().all()

        total_reminders = 0
        total_errors = 0
        for school in schools:
            try:
                # Set tenant context for this school
                set_school_context(str(school.id), school.tenant_code)
                service = RenewalService(db.session)
                result = service.send_automated_reminders()
                total_reminders += result['reminders_sent']
                total_errors += result['errors']
            except Exception as e:
                current_app.logger.error(f"Error sending automated reminders for school {school.id}: {e}", exc_info=True)
                total_errors += 1
            finally:
                # Clear context
                from solmaior_backend.core.context import clear_context
                clear_context()

        current_app.logger.info(f"Sent {total_reminders} automated reminders ({total_errors} errors)")

    except Exception as e:
        current_app.logger.error(f"Error in send_automated_reminders_task: {e}", exc_info=True)


def expire_old_recital_waitlist_entries_task():
    """Task to expire old recital waitlist entries."""
    try:
        current_app.logger.info("Starting expire_old_recital_waitlist_entries_task")
        # Call the Celery task
        result = expire_old_recital_waitlist_entries.delay()

        if result.get()['expired_entries'] > 0:
            current_app.logger.info(f"Expired {result.get()['expired_entries']} old recital waitlist entries")

    except Exception as e:
        current_app.logger.error(f"Error expiring old recital waitlist entries: {e}", exc_info=True)


def process_recital_capacity_notifications_task():
    """Task to process recital capacity notifications."""
    try:
        # Call the Celery task
        result = process_recital_capacity_notifications.delay()

        if result.get()['notifications_sent'] > 0:
            print(f"Sent {result.get()['notifications_sent']} recital capacity notifications")

    except Exception as e:
        print(f"Error processing recital capacity notifications: {e}")


def send_recital_reminders_task():
    """Task to send recital reminders."""
    try:
        # Call the Celery task
        result = send_recital_reminders.delay()

        if result.get()['reminders_sent'] > 0:
            print(f"Sent {result.get()['reminders_sent']} recital reminders")

    except Exception as e:
        print(f"Error sending recital reminders: {e}")