"""Observability module - TEMPORARILY DISABLED FOR TESTING"""

from __future__ import annotations

# Temporary fix - disable all observability hooks to avoid conflicts
def register_observability_hooks(app):
    """Register observability hooks (temporarily disabled)."""
    # Disabled temporarily - will re-enable after fixing Prometheus issues
    app.logger.info("Observability hooks temporarily disabled for testing")
    pass

def init_observability():
    """Initialize observability (temporarily disabled)."""
    pass
