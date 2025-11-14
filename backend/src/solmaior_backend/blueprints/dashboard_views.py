from __future__ import annotations

from flask import Blueprint, render_template
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.dashboard import DashboardService


dashboard_views = Blueprint("dashboard_views", __name__, url_prefix="/dashboard")


@dashboard_views.route("/")
@login_required
def index():
    service = DashboardService(db.session)
    summary = service.build_summary(current_user.school_id)
    return render_template(
        "dashboard/index.html",
        summary=summary,
        use_charts=True,
    )
