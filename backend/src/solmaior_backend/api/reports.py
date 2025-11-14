"""Reports API endpoints following SolMaior SPEC."""

from __future__ import annotations

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from marshmallow import ValidationError
from datetime import date, datetime

from solmaior_backend.extensions import db
from solmaior_backend.api.schemas.reports import (
    ReportRequestCreate, ReportRequestUpdate, ReportRequestResponse, ReportSearchRequest,
    FinancialSummaryRequest, FinancialSummaryResponse,
    AcademicSummaryRequest, AcademicSummaryResponse,
    AttendanceAnalyticsRequest, AttendanceAnalyticsResponse,
    TeacherPerformanceRequest, TeacherPerformanceResponse,
    StudentPerformanceRequest, StudentPerformanceResponse,
    CourseAnalyticsRequest, CourseAnalyticsResponse,
    DashboardCreate, DashboardUpdate, DashboardResponse, DashboardSearchRequest,
    KPIDefinitionCreate, KPIDefinitionUpdate, KPIDefinitionResponse,
    ExportRequestCreate, ExportRequestResponse, ExportSearchRequest,
    ComparisonRequest, ComparisonResponse,
    ForecastingRequest, ForecastingResponse,
    DataQualityRequest, DataQualityResponse,
    VisualizationRequest, VisualizationResponse,
    ReportStats
)
from solmaior_backend.services.reports import (
    ReportService, AnalyticsService, DashboardService, KPIDefinitionService,
    ExportService, ReportsCombinedService
)
from solmaior_backend.middleware.tenant import get_current_tenant_id
from solmaior_backend.services.base import NotFoundError, ValidationError as ServiceValidationError


reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def get_reports_service():
    """Get reports service instance."""
    db = get_db_session()
    return {
        'report': ReportService(db),
        'analytics': AnalyticsService(db),
        'dashboard': DashboardService(db),
        'kpi': KPIDefinitionService(db),
        'export': ExportService(db),
        'combined': ReportsCombinedService(db)
    }


# Report Generation Endpoints
@reports_bp.route("/requests", methods=["GET"])
@jwt_required()
def get_report_requests():
    """Get report requests with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        search_data = {
            'query': request.args.get('query'),
            'report_type': request.args.get('report_type'),
            'status': request.args.get('status'),
            'created_by': request.args.get('created_by'),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = ReportSearchRequest(**search_data)
        reports, total = services['report'].search_reports(search_request, tenant_id)
        
        return jsonify({
            'reports': [ReportRequestResponse.from_orm(report).dict() for report in reports],
            'pagination': {
                'page': search_request.page,
                'page_size': search_request.page_size,
                'total': total,
                'pages': (total + search_request.page_size - 1) // search_request.page_size
            }
        })
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting report requests: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/requests", methods=["POST"])
@jwt_required()
def create_report_request():
    """Create new report request."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_reports_service()
        
        report_data = ReportRequestCreate(**request.json)
        report = services['report'].create_report_request(report_data, tenant_id, user_id)
        
        return jsonify(ReportRequestResponse.from_orm(report).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating report request: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/requests/<uuid:report_id>", methods=["GET"])
@jwt_required()
def get_report_request(report_id):
    """Get report request by ID."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        report = services['report'].get_report_by_id(report_id, tenant_id)
        if not report:
            return jsonify({'error': 'Report not found'}), 404
            
        return jsonify(ReportRequestResponse.from_orm(report).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting report request: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/requests/<uuid:report_id>/generate", methods=["POST"])
@jwt_required()
def generate_report(report_id):
    """Generate report."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_reports_service()
        
        report = services['report'].generate_report(report_id, user_id)
        
        if not report:
            return jsonify({'error': 'Report not found'}), 404
            
        return jsonify(ReportRequestResponse.from_orm(report).dict())
        
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating report: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/requests/<uuid:report_id>/download", methods=["GET"])
@jwt_required()
def download_report(report_id):
    """Download generated report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        download_url = services['report'].download_report(report_id, tenant_id)
        
        if not download_url:
            return jsonify({'error': 'Report not found or not ready'}), 404
            
        return jsonify({'download_url': download_url})
        
    except Exception as e:
        current_app.logger.error(f"Error downloading report: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Financial Reports Endpoints
@reports_bp.route("/financial/summary", methods=["POST"])
@jwt_required()
def get_financial_summary():
    """Generate financial summary report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = FinancialSummaryRequest(**request.json)
        summary = services['analytics'].generate_financial_summary(request_data, tenant_id)
        
        return jsonify(FinancialSummaryResponse.from_orm(summary).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating financial summary: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/financial/revenue", methods=["POST"])
@jwt_required()
def get_revenue_report():
    """Generate revenue report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = request.json
        period_start = request_data.get('period_start')
        period_end = request_data.get('period_end')
        group_by = request_data.get('group_by', 'month')
        
        report = services['analytics'].generate_revenue_report(tenant_id, period_start, period_end, group_by)
        
        return jsonify(report)
        
    except Exception as e:
        current_app.logger.error(f"Error generating revenue report: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/financial/expenses", methods=["POST"])
@jwt_required()
def get_expenses_report():
    """Generate expenses report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = request.json
        period_start = request_data.get('period_start')
        period_end = request_data.get('period_end')
        category = request_data.get('category')
        
        report = services['analytics'].generate_expenses_report(tenant_id, period_start, period_end, category)
        
        return jsonify(report)
        
    except Exception as e:
        current_app.logger.error(f"Error generating expenses report: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Academic Reports Endpoints
@reports_bp.route("/academic/summary", methods=["POST"])
@jwt_required()
def get_academic_summary():
    """Generate academic summary report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = AcademicSummaryRequest(**request.json)
        summary = services['analytics'].generate_academic_summary(request_data, tenant_id)
        
        return jsonify(AcademicSummaryResponse.from_orm(summary).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating academic summary: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/academic/attendance", methods=["POST"])
@jwt_required()
def get_attendance_analytics():
    """Generate attendance analytics report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = AttendanceAnalyticsRequest(**request.json)
        analytics = services['analytics'].generate_attendance_analytics(request_data, tenant_id)
        
        return jsonify(AttendanceAnalyticsResponse.from_orm(analytics).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating attendance analytics: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/academic/performance/teachers", methods=["POST"])
@jwt_required()
def get_teacher_performance():
    """Generate teacher performance report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = TeacherPerformanceRequest(**request.json)
        performance = services['analytics'].generate_teacher_performance(request_data, tenant_id)
        
        return jsonify(TeacherPerformanceResponse.from_orm(performance).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating teacher performance: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/academic/performance/students", methods=["POST"])
@jwt_required()
def get_student_performance():
    """Generate student performance report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = StudentPerformanceRequest(**request.json)
        performance = services['analytics'].generate_student_performance(request_data, tenant_id)
        
        return jsonify(StudentPerformanceResponse.from_orm(performance).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating student performance: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/academic/courses", methods=["POST"])
@jwt_required()
def get_course_analytics():
    """Generate course analytics report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = CourseAnalyticsRequest(**request.json)
        analytics = services['analytics'].generate_course_analytics(request_data, tenant_id)
        
        return jsonify(CourseAnalyticsResponse.from_orm(analytics).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating course analytics: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Dashboard Endpoints
@reports_bp.route("/dashboards", methods=["GET"])
@jwt_required()
def get_dashboards():
    """Get dashboards with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        search_data = {
            'query': request.args.get('query'),
            'is_active': request.args.get('is_active', type=lambda v: v.lower() == 'true' if v else None),
            'created_by': request.args.get('created_by'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = DashboardSearchRequest(**search_data)
        dashboards, total = services['dashboard'].search_dashboards(search_request, tenant_id)
        
        return jsonify({
            'dashboards': [DashboardResponse.from_orm(dashboard).dict() for dashboard in dashboards],
            'pagination': {
                'page': search_request.page,
                'page_size': search_request.page_size,
                'total': total,
                'pages': (total + search_request.page_size - 1) // search_request.page_size
            }
        })
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting dashboards: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/dashboards", methods=["POST"])
@jwt_required()
def create_dashboard():
    """Create new dashboard."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_reports_service()
        
        dashboard_data = DashboardCreate(**request.json)
        dashboard = services['dashboard'].create_dashboard(dashboard_data, tenant_id, user_id)
        
        return jsonify(DashboardResponse.from_orm(dashboard).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating dashboard: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/dashboards/<uuid:dashboard_id>", methods=["GET"])
@jwt_required()
def get_dashboard(dashboard_id):
    """Get dashboard by ID with data."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        dashboard = services['dashboard'].get_dashboard_with_data(dashboard_id, tenant_id)
        if not dashboard:
            return jsonify({'error': 'Dashboard not found'}), 404
            
        return jsonify(DashboardResponse.from_orm(dashboard).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting dashboard: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/dashboards/<uuid:dashboard_id>/refresh", methods=["POST"])
@jwt_required()
def refresh_dashboard(dashboard_id):
    """Refresh dashboard data."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        dashboard = services['dashboard'].refresh_dashboard_data(dashboard_id, tenant_id)
        if not dashboard:
            return jsonify({'error': 'Dashboard not found'}), 404
            
        return jsonify(DashboardResponse.from_orm(dashboard).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error refreshing dashboard: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# KPI Endpoints
@reports_bp.route("/kpis", methods=["GET"])
@jwt_required()
def get_kpis():
    """Get KPI definitions."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        category = request.args.get('category')
        is_active = request.args.get('is_active', type=lambda v: v.lower() == 'true' if v else None)
        
        kpis = services['kpi'].get_kpis(tenant_id, category, is_active)
        
        return jsonify({
            'kpis': [KPIDefinitionResponse.from_orm(kpi).dict() for kpi in kpis]
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting KPIs: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/kpis", methods=["POST"])
@jwt_required()
def create_kpi():
    """Create new KPI definition."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_reports_service()
        
        kpi_data = KPIDefinitionCreate(**request.json)
        kpi = services['kpi'].create_kpi(kpi_data, tenant_id, user_id)
        
        return jsonify(KPIDefinitionResponse.from_orm(kpi).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating KPI: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/kpis/<uuid:kpi_id>/calculate", methods=["POST"])
@jwt_required()
def calculate_kpi(kpi_id):
    """Calculate KPI value."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = request.json
        period_start = request_data.get('period_start')
        period_end = request_data.get('period_end')
        filters = request_data.get('filters', {})
        
        result = services['kpi'].calculate_kpi_value(kpi_id, tenant_id, period_start, period_end, filters)
        
        return jsonify(result)
        
    except Exception as e:
        current_app.logger.error(f"Error calculating KPI: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Export Endpoints
@reports_bp.route("/exports", methods=["GET"])
@jwt_required()
def get_export_requests():
    """Get export requests with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        search_data = {
            'query': request.args.get('query'),
            'export_type': request.args.get('export_type'),
            'status': request.args.get('status'),
            'created_by': request.args.get('created_by'),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = ExportSearchRequest(**search_data)
        exports, total = services['export'].search_exports(search_request, tenant_id)
        
        return jsonify({
            'exports': [ExportRequestResponse.from_orm(export).dict() for export in exports],
            'pagination': {
                'page': search_request.page,
                'page_size': search_request.page_size,
                'total': total,
                'pages': (total + search_request.page_size - 1) // search_request.page_size
            }
        })
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting export requests: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/exports", methods=["POST"])
@jwt_required()
def create_export_request():
    """Create new export request."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_reports_service()
        
        export_data = ExportRequestCreate(**request.json)
        export = services['export'].create_export_request(export_data, tenant_id, user_id)
        
        return jsonify(ExportRequestResponse.from_orm(export).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating export request: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/exports/<uuid:export_id>/download", methods=["GET"])
@jwt_required()
def download_export(export_id):
    """Download exported file."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        download_url = services['export'].download_export(export_id, tenant_id)
        
        if not download_url:
            return jsonify({'error': 'Export not found or not ready'}), 404
            
        return jsonify({'download_url': download_url})
        
    except Exception as e:
        current_app.logger.error(f"Error downloading export: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Advanced Analytics Endpoints
@reports_bp.route("/analytics/comparison", methods=["POST"])
@jwt_required()
def get_comparison_report():
    """Generate comparison report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = ComparisonRequest(**request.json)
        comparison = services['analytics'].generate_comparison_report(request_data, tenant_id)
        
        return jsonify(ComparisonResponse.from_orm(comparison).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating comparison report: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/analytics/forecasting", methods=["POST"])
@jwt_required()
def get_forecasting_report():
    """Generate forecasting report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = ForecastingRequest(**request.json)
        forecasting = services['analytics'].generate_forecasting_report(request_data, tenant_id)
        
        return jsonify(ForecastingResponse.from_orm(forecasting).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating forecasting report: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/analytics/data-quality", methods=["POST"])
@jwt_required()
def get_data_quality_report():
    """Generate data quality report."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = DataQualityRequest(**request.json)
        data_quality = services['analytics'].generate_data_quality_report(request_data, tenant_id)
        
        return jsonify(DataQualityResponse.from_orm(data_quality).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating data quality report: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/analytics/visualization", methods=["POST"])
@jwt_required()
def get_visualization_data():
    """Get visualization data."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        request_data = VisualizationRequest(**request.json)
        visualization = services['analytics'].generate_visualization_data(request_data, tenant_id)
        
        return jsonify(VisualizationResponse.from_orm(visualization).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error generating visualization data: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Statistics and Overview Endpoints
@reports_bp.route("/stats", methods=["GET"])
@jwt_required()
def get_reports_stats():
    """Get reports statistics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        stats = services['combined'].get_reports_stats(tenant_id)
        
        return jsonify(ReportStats.from_orm(stats).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting reports stats: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/overview", methods=["GET"])
@jwt_required()
def get_reports_overview():
    """Get reports overview dashboard."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        overview = services['combined'].get_reports_overview(tenant_id)
        
        return jsonify(overview)
        
    except Exception as e:
        current_app.logger.error(f"Error getting reports overview: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Utility Endpoints
@reports_bp.route("/templates", methods=["GET"])
@jwt_required()
def get_report_templates():
    """Get available report templates."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        templates = services['report'].get_report_templates(tenant_id)
        
        return jsonify({'templates': templates})
        
    except Exception as e:
        current_app.logger.error(f"Error getting report templates: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@reports_bp.route("/schedule", methods=["GET"])
@jwt_required()
def get_scheduled_reports():
    """Get scheduled reports."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_reports_service()
        
        scheduled_reports = services['report'].get_scheduled_reports(tenant_id)
        
        return jsonify({'scheduled_reports': scheduled_reports})
        
    except Exception as e:
        current_app.logger.error(f"Error getting scheduled reports: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


__all__ = ["reports_bp"]
