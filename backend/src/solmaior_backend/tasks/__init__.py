"""Celery tasks package for SolMaior."""

from .celery_app import celery_app
from . import monitoring  # noqa: F401 - ensure task registration
from . import payments  # noqa: F401 - ensure task registration

__all__ = ["celery_app"]
