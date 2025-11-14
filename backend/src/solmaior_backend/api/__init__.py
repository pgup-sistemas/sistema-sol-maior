"""REST API blueprint factory and route registration."""

from __future__ import annotations

from flask import Blueprint

from solmaior_backend.api.contracts import contracts_bp
from solmaior_backend.api.guardians import guardians_bp
from solmaior_backend.api.lessons import attendance_bp, lessons_bp
from solmaior_backend.api.uploads import uploads_bp
from solmaior_backend.api.student_guardians import student_guardians_bp
from solmaior_backend.api.students import students_bp
# Temporarily disabled - imports have errors  
# from solmaior_backend.api.payments import payments_bp
from solmaior_backend.api.schedule import schedule_bp
# from solmaior_backend.api.communication import communication_bp
# from solmaior_backend.api.reports import reports_bp
# from solmaior_backend.api.files import files_bp
# from solmaior_backend.api.public_portal import public_portal_bp
# New financial and management endpoints (Fase 1)
from solmaior_backend.api.subscriptions import subscriptions_bp
from solmaior_backend.api.core_entities import core_bp
from solmaior_backend.api.public_content import public_content_bp
# TODO: enable pedagogical blueprint once models are ready
# from solmaior_backend.api.pedagogical import pedagogical_bp
from solmaior_backend.api.invoices import invoices_bp
from solmaior_backend.api.waitlist import waitlist_bp
from solmaior_backend.api.renewals import renewals_bp
# New event and pedagogical endpoints (Fase 2 & 3)
from solmaior_backend.api.recitals import recitals_bp
from solmaior_backend.api.reschedules import reschedules_bp
from solmaior_backend.api.certificates import certificates_bp
from solmaior_backend.api.educational_materials import materials_bp

api_bp = Blueprint("api", __name__, url_prefix="/api")

api_bp.register_blueprint(guardians_bp)
api_bp.register_blueprint(lessons_bp)
api_bp.register_blueprint(attendance_bp)
api_bp.register_blueprint(student_guardians_bp)
api_bp.register_blueprint(students_bp)
api_bp.register_blueprint(uploads_bp)
api_bp.register_blueprint(contracts_bp)
# Temporarily disabled - imports have errors
# api_bp.register_blueprint(payments_bp)
api_bp.register_blueprint(schedule_bp)
# api_bp.register_blueprint(communication_bp)
# api_bp.register_blueprint(reports_bp)
# api_bp.register_blueprint(files_bp)
# api_bp.register_blueprint(public_portal_bp)
# New financial and management endpoints (Fase 1)
api_bp.register_blueprint(subscriptions_bp)
api_bp.register_blueprint(invoices_bp)
api_bp.register_blueprint(waitlist_bp)
api_bp.register_blueprint(renewals_bp)
# New event and pedagogical endpoints (Fase 2 & 3)
api_bp.register_blueprint(recitals_bp)
api_bp.register_blueprint(reschedules_bp)
api_bp.register_blueprint(certificates_bp)
api_bp.register_blueprint(materials_bp)
# api_bp.register_blueprint(pedagogical_bp)

__all__ = ["api_bp"]
