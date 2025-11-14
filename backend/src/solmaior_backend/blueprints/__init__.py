"""Blueprint exports for SolMaior."""

from .health import create_health_blueprint
from .metrics import create_metrics_blueprint
from .auth_views import auth_views
from .calendar_views import calendar_views
from .dashboard_views import dashboard_views
from .subscription_views import subscription_views
from .invoice_views import invoice_views
from .waitlist_views import waitlist_views
from .renewal_views import renewal_views
from .lessons_views import lessons_views
from .recitals_views import recitals_views
from .certificates_views import certificates_views
from .materials_views import materials_views
from .reports_views import reports_views
from .students_views import students_views
from .portal_management import portal_management

__all__ = ["create_health_blueprint", "create_metrics_blueprint", "auth_views", "calendar_views", "dashboard_views", "subscription_views", "invoice_views", "waitlist_views", "renewal_views", "lessons_views", "recitals_views", "certificates_views", "materials_views", "reports_views", "students_views", "portal_management"]
