from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request, send_file
from flask_login import current_user, login_required
import io

from solmaior_backend.extensions import db
from solmaior_backend.services.reports import ReportsService

reports_views = Blueprint("reports_views", __name__, url_prefix="/reports")


@reports_views.route("/")
@login_required
def index():
    """Reports dashboard with summary metrics."""
    service = ReportsService(db.session)

    # Get date range from query params
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    # Build comprehensive report data
    report_data = service.build_comprehensive_report(
        school_id=current_user.school_id,
        start_date=start_date,
        end_date=end_date
    )

    return render_template("reports/index.html", report_data=report_data)


@reports_views.route("/financial")
@login_required
def financial_report():
    """Detailed financial report."""
    service = ReportsService(db.session)

    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    report_type = request.args.get('type', 'summary')

    report_data = service.generate_financial_report(
        school_id=current_user.school_id,
        start_date=start_date,
        end_date=end_date,
        report_type=report_type
    )

    return render_template("reports/financial.html", report_data=report_data)


@reports_views.route("/attendance")
@login_required
def attendance_report():
    """Student attendance report."""
    service = ReportsService(db.session)

    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    student_id = request.args.get('student_id')

    report_data = service.generate_attendance_report(
        school_id=current_user.school_id,
        start_date=start_date,
        end_date=end_date,
        student_id=student_id
    )

    return render_template("reports/attendance.html", report_data=report_data)


@reports_views.route("/students")
@login_required
def students_report():
    """Students performance and statistics report."""
    service = ReportsService(db.session)

    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    report_data = service.generate_students_report(
        school_id=current_user.school_id,
        start_date=start_date,
        end_date=end_date
    )

    return render_template("reports/students.html", report_data=report_data)


@reports_views.route("/export/<report_type>", methods=["POST"])
@login_required
def export_report(report_type):
    """Export report to various formats."""
    service = ReportsService(db.session)

    start_date = request.form.get('start_date')
    end_date = request.form.get('end_date')
    export_format = request.form.get('format', 'csv')
    filters = {
        'student_id': request.form.get('student_id'),
        'status': request.form.get('status'),
        'type': request.form.get('type')
    }

    # Generate export data
    export_data = service.generate_export(
        report_type=report_type,
        school_id=current_user.school_id,
        start_date=start_date,
        end_date=end_date,
        export_format=export_format,
        filters=filters
    )

    if export_format == 'csv':
        return send_file(
            io.BytesIO(export_data.encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'relatorio_{report_type}_{start_date}_to_{end_date}.csv'
        )
    elif export_format == 'pdf':
        return send_file(
            io.BytesIO(export_data),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'relatorio_{report_type}_{start_date}_to_{end_date}.pdf'
        )
    else:
        return jsonify({"error": "Formato não suportado"}), 400


@reports_views.route("/api/chart-data")
@login_required
def chart_data():
    """API endpoint for chart data."""
    service = ReportsService(db.session)

    chart_type = request.args.get('type')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    data = service.get_chart_data(
        chart_type=chart_type,
        school_id=current_user.school_id,
        start_date=start_date,
        end_date=end_date
    )

    return jsonify(data)