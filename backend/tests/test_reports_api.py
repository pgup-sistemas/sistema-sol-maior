"""Tests for Reports API endpoints."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from flask import Flask

from solmaior_backend.api.reports import reports_bp
from solmaior_backend.api.schemas.reports import (
    ReportRequestCreate, ReportRequestUpdate, FinancialReportRequest,
    AcademicReportRequest, DashboardCreate, KPIDefinitionCreate,
    ExportRequestCreate
)
from solmaior_backend.services.reports import (
    ReportService, AnalyticsService, DashboardService, KPIDefinitionService, ExportService
)


@pytest.fixture
def reports_app():
    """Create Flask app with reports blueprint."""
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.register_blueprint(reports_bp)
    return app


@pytest.fixture
def reports_client(reports_app):
    """Create test client for reports API."""
    return reports_app.test_client()


@pytest.fixture
def mock_reports_services():
    """Mock reports services."""
    with patch('solmaior_backend.api.reports.get_reports_service') as mock_get:
        mock_services = {
            'report': Mock(spec=ReportService),
            'analytics': Mock(spec=AnalyticsService),
            'dashboard': Mock(spec=DashboardService),
            'kpi': Mock(spec=KPIDefinitionService),
            'export': Mock(spec=ExportService),
            'combined': Mock()
        }
        mock_get.return_value = mock_services
        yield mock_services


class TestReportsAPI:
    """Test reports API endpoints."""
    
    def test_create_report_request_success(self, reports_client, mock_reports_services):
        """Test successful report request creation."""
        # Setup
        report_data = {
            'name': 'Monthly Financial Report',
            'description': 'Monthly financial summary report',
            'report_type': 'financial',
            'export_format': 'pdf',
            'parameters': {
                'period_start': '2024-01-01',
                'period_end': '2024-01-31',
                'include_charts': True
            },
            'filters': {
                'department': 'all',
                'status': 'active'
            }
        }
        
        mock_report = Mock()
        mock_report.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_report.name = report_data['name']
        mock_report.description = report_data['description']
        mock_report.report_type = report_data['report_type']
        mock_report.status = 'pending'
        mock_report.export_format = report_data['export_format']
        mock_report.created_at = datetime.utcnow()
        
        mock_reports_services['report'].create_report_request.return_value = mock_report
        
        # Execute
        response = reports_client.post(
            '/api/reports/requests',
            json=report_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['name'] == report_data['name']
        assert data['report_type'] == report_data['report_type']
        assert data['status'] == 'pending'
        
        mock_reports_services['report'].create_report_request.assert_called_once()
    
    def test_get_report_requests_success(self, reports_client, mock_reports_services):
        """Test successful report requests retrieval."""
        # Setup
        mock_reports = [Mock(), Mock()]
        for i, report in enumerate(mock_reports):
            report.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            report.name = f'Report {i}'
            report.report_type = 'financial'
            report.status = 'completed'
            report.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_reports_services['report'].search_report_requests.return_value = (mock_reports, 2)
        
        # Execute
        response = reports_client.get(
            '/api/reports/requests',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['reports']) == 2
        assert data['pagination']['total'] == 2
        
        mock_reports_services['report'].search_report_requests.assert_called_once()
    
    def test_get_report_by_id_success(self, reports_client, mock_reports_services):
        """Test successful report retrieval by ID."""
        # Setup
        report_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_report = Mock()
        mock_report.id = report_id
        mock_report.name = 'Monthly Financial Report'
        mock_report.report_type = 'financial'
        mock_report.status = 'completed'
        mock_report.file_path = '/reports/monthly_financial_2024_01.pdf'
        mock_report.download_url = 'https://storage.example.com/reports/monthly_financial_2024_01.pdf'
        mock_report.created_at = datetime.utcnow()
        
        mock_reports_services['report'].get_report_request_by_id.return_value = mock_report
        
        # Execute
        response = reports_client.get(
            f'/api/reports/requests/{report_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['id'] == report_id
        assert data['name'] == 'Monthly Financial Report'
        assert data['status'] == 'completed'
        
        mock_reports_services['report'].get_report_request_by_id.assert_called_once_with(report_id)
    
    def test_update_report_request_success(self, reports_client, mock_reports_services):
        """Test successful report request update."""
        # Setup
        report_id = '123e4567-e89b-12d3-a456-426614174000'
        update_data = {
            'name': 'Updated Financial Report',
            'is_scheduled': True,
            'schedule_pattern': 'monthly'
        }
        
        mock_report = Mock()
        mock_report.id = report_id
        mock_report.name = update_data['name']
        mock_report.is_scheduled = update_data['is_scheduled']
        mock_report.schedule_pattern = update_data['schedule_pattern']
        mock_report.updated_at = datetime.utcnow()
        
        mock_reports_services['report'].update_report_request.return_value = mock_report
        
        # Execute
        response = reports_client.put(
            f'/api/reports/requests/{report_id}',
            json=update_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['name'] == update_data['name']
        assert data['is_scheduled'] == update_data['is_scheduled']
        
        mock_reports_services['report'].update_report_request.assert_called_once()
    
    def test_delete_report_request_success(self, reports_client, mock_reports_services):
        """Test successful report request deletion."""
        # Setup
        report_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_reports_services['report'].delete_report_request.return_value = True
        
        # Execute
        response = reports_client.delete(
            f'/api/reports/requests/{report_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert 'message' in data
        assert 'deleted successfully' in data['message']
        
        mock_reports_services['report'].delete_report_request.assert_called_once_with(report_id)


class TestFinancialReportsAPI:
    """Test financial reports API endpoints."""
    
    def test_generate_financial_report_success(self, reports_client, mock_reports_services):
        """Test successful financial report generation."""
        # Setup
        financial_data = {
            'report_type': 'revenue',
            'period_start': '2024-01-01',
            'period_end': '2024-01-31',
            'group_by': 'month',
            'include_charts': True
        }
        
        mock_report = Mock()
        mock_report.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_report.total_revenue = 50000.00
        mock_report.total_expenses = 30000.00
        mock_report.net_profit = 20000.00
        mock_report.revenue_by_month = {
            '2024-01': 50000.00,
            '2024-02': 55000.00
        }
        mock_report.expenses_by_category = {
            'salaries': 20000.00,
            'rent': 8000.00,
            'utilities': 2000.00
        }
        mock_report.growth_rate = 0.10
        mock_report.profit_margin = 0.40
        
        mock_reports_services['analytics'].generate_financial_report.return_value = mock_report
        
        # Execute
        response = reports_client.post(
            '/api/reports/financial',
            json=financial_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_revenue'] == 50000.00
        assert data['net_profit'] == 20000.00
        assert data['profit_margin'] == 0.40
        
        mock_reports_services['analytics'].generate_financial_report.assert_called_once()
    
    def test_get_revenue_trends_success(self, reports_client, mock_reports_services):
        """Test successful revenue trends retrieval."""
        # Setup
        mock_trends = Mock()
        mock_trends.period = '2024-01-01 to 2024-12-31'
        mock_trends.monthly_revenue = [
            {'month': '2024-01', 'revenue': 50000.00, 'growth': 0.05},
            {'month': '2024-02', 'revenue': 55000.00, 'growth': 0.10},
            {'month': '2024-03', 'revenue': 60000.00, 'growth': 0.09}
        ]
        mock_trends.yearly_comparison = {
            'current_year': 600000.00,
            'previous_year': 500000.00,
            'growth_rate': 0.20
        }
        mock_trends.revenue_by_source = {
            'lessons': 400000.00,
            'courses': 150000.00,
            'rentals': 50000.00
        }
        
        mock_reports_services['analytics'].get_revenue_trends.return_value = mock_trends
        
        # Execute
        response = reports_client.get(
            '/api/reports/financial/revenue-trends',
            query_string={
                'period_start': '2024-01-01',
                'period_end': '2024-12-31',
                'group_by': 'month'
            },
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert 'monthly_revenue' in data
        assert 'yearly_comparison' in data
        assert len(data['monthly_revenue']) == 3
        
        mock_reports_services['analytics'].get_revenue_trends.assert_called_once()
    
    def test_get_expense_analysis_success(self, reports_client, mock_reports_services):
        """Test successful expense analysis retrieval."""
        # Setup
        mock_analysis = Mock()
        mock_analysis.total_expenses = 300000.00
        mock_analysis.expenses_by_category = {
            'salaries': 200000.00,
            'rent': 60000.00,
            'utilities': 20000.00,
            'marketing': 15000.00,
            'other': 5000.00
        }
        mock_analysis.monthly_expenses = [
            {'month': '2024-01', 'expenses': 25000.00},
            {'month': '2024-02', 'expenses': 26000.00},
            {'month': '2024-03', 'expenses': 24000.00}
        ]
        mock_analysis.expense_trends = {
            'average_monthly': 25000.00,
            'growth_rate': 0.02,
            'budget_variance': -0.05
        }
        
        mock_reports_services['analytics'].get_expense_analysis.return_value = mock_analysis
        
        # Execute
        response = reports_client.get(
            '/api/reports/financial/expense-analysis',
            query_string={
                'period_start': '2024-01-01',
                'period_end': '2024-12-31'
            },
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_expenses'] == 300000.00
        assert 'expenses_by_category' in data
        assert len(data['monthly_expenses']) == 3
        
        mock_reports_services['analytics'].get_expense_analysis.assert_called_once()


class TestAcademicReportsAPI:
    """Test academic reports API endpoints."""
    
    def test_generate_academic_report_success(self, reports_client, mock_reports_services):
        """Test successful academic report generation."""
        # Setup
        academic_data = {
            'report_type': 'student_performance',
            'period_start': '2024-01-01',
            'period_end': '2024-01-31',
            'group_by': 'course',
            'include_charts': True
        }
        
        mock_report = Mock()
        mock_report.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_report.total_students = 200
        mock_report.average_grade = 85.5
        mock_report.pass_rate = 0.92
        mock_report.students_by_level = {
            'beginner': 80,
            'intermediate': 70,
            'advanced': 50
        }
        mock_report.performance_by_course = {
            'piano': {'average': 87.0, 'pass_rate': 0.95},
            'guitar': {'average': 84.0, 'pass_rate': 0.90},
            'violin': {'average': 86.0, 'pass_rate': 0.92}
        }
        
        mock_reports_services['analytics'].generate_academic_report.return_value = mock_report
        
        # Execute
        response = reports_client.post(
            '/api/reports/academic',
            json=academic_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_students'] == 200
        assert data['average_grade'] == 85.5
        assert data['pass_rate'] == 0.92
        
        mock_reports_services['analytics'].generate_academic_report.assert_called_once()
    
    def test_get_student_performance_success(self, reports_client, mock_reports_services):
        """Test successful student performance retrieval."""
        # Setup
        mock_performance = Mock()
        mock_performance.total_students = 200
        mock_performance.average_grade = 85.5
        mock_performance.grade_distribution = {
            'A': 60,
            'B': 80,
            'C': 40,
            'D': 15,
            'F': 5
        }
        mock_performance.top_performers = [
            {'student_id': '123', 'name': 'John Doe', 'average': 98.5},
            {'student_id': '124', 'name': 'Jane Smith', 'average': 97.0}
        ]
        mock_performance.improvement_rate = 0.15
        
        mock_reports_services['analytics'].get_student_performance.return_value = mock_performance
        
        # Execute
        response = reports_client.get(
            '/api/reports/academic/student-performance',
            query_string={
                'period_start': '2024-01-01',
                'period_end': '2024-12-31',
                'course_id': '123e4567-e89b-12d3-a456-426614174000'
            },
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_students'] == 200
        assert data['average_grade'] == 85.5
        assert len(data['top_performers']) == 2
        
        mock_reports_services['analytics'].get_student_performance.assert_called_once()
    
    def test_get_attendance_report_success(self, reports_client, mock_reports_services):
        """Test successful attendance report retrieval."""
        # Setup
        mock_attendance = Mock()
        mock_attendance.total_sessions = 1000
        mock_attendance.total_attendances = 920
        mock_attendance.attendance_rate = 0.92
        mock_attendance.monthly_attendance = [
            {'month': '2024-01', 'rate': 0.91, 'sessions': 80},
            {'month': '2024-02', 'rate': 0.93, 'sessions': 85},
            {'month': '2024-03', 'rate': 0.92, 'sessions': 90}
        ]
        mock_attendance.attendance_by_course = {
            'piano': {'rate': 0.94, 'sessions': 300},
            'guitar': {'rate': 0.90, 'sessions': 280},
            'violin': {'rate': 0.92, 'sessions': 250}
        }
        
        mock_reports_services['analytics'].get_attendance_report.return_value = mock_attendance
        
        # Execute
        response = reports_client.get(
            '/api/reports/academic/attendance',
            query_string={
                'period_start': '2024-01-01',
                'period_end': '2024-12-31'
            },
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['attendance_rate'] == 0.92
        assert len(data['monthly_attendance']) == 3
        
        mock_reports_services['analytics'].get_attendance_report.assert_called_once()


class TestDashboardsAPI:
    """Test dashboards API endpoints."""
    
    def test_create_dashboard_success(self, reports_client, mock_reports_services):
        """Test successful dashboard creation."""
        # Setup
        dashboard_data = {
            'name': 'Executive Dashboard',
            'description': 'High-level overview for executives',
            'layout': {
                'columns': 3,
                'rows': 4,
                'widgets': [
                    {
                        'id': 'widget1',
                        'type': 'chart',
                        'position': {'x': 0, 'y': 0, 'w': 2, 'h': 2}
                    }
                ]
            },
            'widgets': [
                {
                    'id': 'widget1',
                    'type': 'revenue_chart',
                    'title': 'Monthly Revenue',
                    'data_source': 'financial'
                }
            ],
            'is_active': True,
            'is_public': False,
            'auto_refresh': True,
            'refresh_interval': 300
        }
        
        mock_dashboard = Mock()
        mock_dashboard.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_dashboard.name = dashboard_data['name']
        mock_dashboard.description = dashboard_data['description']
        mock_dashboard.layout = dashboard_data['layout']
        mock_dashboard.widgets = dashboard_data['widgets']
        mock_dashboard.is_active = dashboard_data['is_active']
        mock_dashboard.created_at = datetime.utcnow()
        
        mock_reports_services['dashboard'].create_dashboard.return_value = mock_dashboard
        
        # Execute
        response = reports_client.post(
            '/api/reports/dashboards',
            json=dashboard_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['name'] == dashboard_data['name']
        assert data['is_active'] == dashboard_data['is_active']
        
        mock_reports_services['dashboard'].create_dashboard.assert_called_once()
    
    def test_get_dashboards_success(self, reports_client, mock_reports_services):
        """Test successful dashboards retrieval."""
        # Setup
        mock_dashboards = [Mock(), Mock()]
        for i, dashboard in enumerate(mock_dashboards):
            dashboard.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            dashboard.name = f'Dashboard {i}'
            dashboard.is_active = True
            dashboard.is_public = i == 0
            dashboard.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_reports_services['dashboard'].get_dashboards.return_value = (mock_dashboards, 2)
        
        # Execute
        response = reports_client.get(
            '/api/reports/dashboards',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['dashboards']) == 2
        assert data['pagination']['total'] == 2
        
        mock_reports_services['dashboard'].get_dashboards.assert_called_once()
    
    def test_get_dashboard_data_success(self, reports_client, mock_reports_services):
        """Test successful dashboard data retrieval."""
        # Setup
        dashboard_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_data = {
            'dashboard_id': dashboard_id,
            'widgets': [
                {
                    'id': 'widget1',
                    'type': 'revenue_chart',
                    'data': {
                        'labels': ['Jan', 'Feb', 'Mar'],
                        'values': [50000, 55000, 60000]
                    }
                },
                {
                    'id': 'widget2',
                    'type': 'kpi_card',
                    'data': {
                        'title': 'Total Students',
                        'value': 200,
                        'change': '+5%'
                    }
                }
            ],
            'last_updated': datetime.utcnow()
        }
        
        mock_reports_services['dashboard'].get_dashboard_data.return_value = mock_data
        
        # Execute
        response = reports_client.get(
            f'/api/reports/dashboards/{dashboard_id}/data',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['dashboard_id'] == dashboard_id
        assert len(data['widgets']) == 2
        
        mock_reports_services['dashboard'].get_dashboard_data.assert_called_once_with(dashboard_id)


class TestKPIAPI:
    """Test KPI API endpoints."""
    
    def test_create_kpi_definition_success(self, reports_client, mock_reports_services):
        """Test successful KPI definition creation."""
        # Setup
        kpi_data = {
            'name': 'Student Retention Rate',
            'description': 'Percentage of students who continue lessons month over month',
            'category': 'academic',
            'formula': '(continuing_students / total_students) * 100',
            'data_source': 'enrollments',
            'unit': 'percentage',
            'target_value': 85.0,
            'warning_threshold': 75.0,
            'critical_threshold': 65.0
        }
        
        mock_kpi = Mock()
        mock_kpi.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_kpi.name = kpi_data['name']
        mock_kpi.description = kpi_data['description']
        mock_kpi.category = kpi_data['category']
        mock_kpi.formula = kpi_data['formula']
        mock_kpi.target_value = kpi_data['target_value']
        mock_kpi.is_active = True
        mock_kpi.created_at = datetime.utcnow()
        
        mock_reports_services['kpi'].create_kpi_definition.return_value = mock_kpi
        
        # Execute
        response = reports_client.post(
            '/api/reports/kpi',
            json=kpi_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['name'] == kpi_data['name']
        assert data['category'] == kpi_data['category']
        
        mock_reports_services['kpi'].create_kpi_definition.assert_called_once()
    
    def test_get_kpi_definitions_success(self, reports_client, mock_reports_services):
        """Test successful KPI definitions retrieval."""
        # Setup
        mock_kpis = [Mock(), Mock()]
        for i, kpi in enumerate(mock_kpis):
            kpi.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            kpi.name = f'KPI {i}'
            kpi.category = 'financial' if i == 0 else 'academic'
            kpi.target_value = 100.0 * (i + 1)
            kpi.is_active = True
            kpi.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_reports_services['kpi'].get_kpi_definitions.return_value = (mock_kpis, 2)
        
        # Execute
        response = reports_client.get(
            '/api/reports/kpi',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['kpi_definitions']) == 2
        assert data['pagination']['total'] == 2
        
        mock_reports_services['kpi'].get_kpi_definitions.assert_called_once()
    
    def test_calculate_kpi_value_success(self, reports_client, mock_reports_services):
        """Test successful KPI value calculation."""
        # Setup
        kpi_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_calculation = Mock()
        mock_calculation.kpi_id = kpi_id
        mock_calculation.current_value = 87.5
        mock_calculation.target_value = 85.0
        mock_calculation.status = 'on_track'
        mock_calculation.trend = 'improving'
        mock_calculation.calculated_at = datetime.utcnow()
        
        mock_reports_services['kpi'].calculate_kpi_value.return_value = mock_calculation
        
        # Execute
        response = reports_client.post(
            f'/api/reports/kpi/{kpi_id}/calculate',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['kpi_id'] == kpi_id
        assert data['current_value'] == 87.5
        assert data['status'] == 'on_track'
        
        mock_reports_services['kpi'].calculate_kpi_value.assert_called_once_with(kpi_id)


class TestExportAPI:
    """Test export API endpoints."""
    
    def test_create_export_request_success(self, reports_client, mock_reports_services):
        """Test successful export request creation."""
        # Setup
        export_data = {
            'name': 'Student List Export',
            'export_type': 'student_list',
            'data_source': 'students',
            'export_format': 'excel',
            'filters': {
                'status': 'active',
                'enrollment_date': '2024-01-01'
            },
            'columns': ['name', 'email', 'phone', 'enrollment_date', 'status']
        }
        
        mock_export = Mock()
        mock_export.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_export.name = export_data['name']
        mock_export.export_type = export_data['export_type']
        mock_export.status = 'pending'
        mock_export.export_format = export_data['export_format']
        mock_export.created_at = datetime.utcnow()
        
        mock_reports_services['export'].create_export_request.return_value = mock_export
        
        # Execute
        response = reports_client.post(
            '/api/reports/export',
            json=export_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['name'] == export_data['name']
        assert data['export_type'] == export_data['export_type']
        assert data['status'] == 'pending'
        
        mock_reports_services['export'].create_export_request.assert_called_once()
    
    def test_get_export_requests_success(self, reports_client, mock_reports_services):
        """Test successful export requests retrieval."""
        # Setup
        mock_exports = [Mock(), Mock()]
        for i, export in enumerate(mock_exports):
            export.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            export.name = f'Export {i}'
            export.export_type = 'student_list'
            export.status = 'completed' if i == 0 else 'pending'
            export.export_format = 'excel'
            export.created_at = datetime.utcnow() - timedelta(hours=i)
        
        mock_reports_services['export'].get_export_requests.return_value = (mock_exports, 2)
        
        # Execute
        response = reports_client.get(
            '/api/reports/export',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['exports']) == 2
        assert data['pagination']['total'] == 2
        
        mock_reports_services['export'].get_export_requests.assert_called_once()
    
    def test_download_export_success(self, reports_client, mock_reports_services):
        """Test successful export download."""
        # Setup
        export_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_export = Mock()
        mock_export.id = export_id
        mock_export.status = 'completed'
        mock_export.download_url = 'https://storage.example.com/exports/student_list.xlsx'
        mock_export.file_path = '/exports/student_list.xlsx'
        mock_export.file_size = 1024000
        
        mock_reports_services['export'].get_export_by_id.return_value = mock_export
        
        # Execute
        response = reports_client.get(
            f'/api/reports/export/{export_id}/download',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['download_url'] == mock_export.download_url
        assert data['file_size'] == 1024000
        
        mock_reports_services['export'].get_export_by_id.assert_called_once_with(export_id)


class TestReportsAnalyticsAPI:
    """Test reports analytics API endpoints."""
    
    def test_get_reports_stats_success(self, reports_client, mock_reports_services):
        """Test successful reports statistics retrieval."""
        # Setup
        mock_stats = Mock()
        mock_stats.total_reports = 150
        mock_stats.completed_reports = 120
        mock_stats.pending_reports = 20
        mock_stats.failed_reports = 10
        mock_stats.reports_by_type = {
            'financial': 60,
            'academic': 40,
            'attendance': 30,
            'performance': 20
        }
        mock_stats.reports_this_month = 25
        
        mock_reports_services['report'].get_report_stats.return_value = mock_stats
        
        # Execute
        response = reports_client.get(
            '/api/reports/stats',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_reports'] == 150
        assert data['completed_reports'] == 120
        assert data['reports_this_month'] == 25
        
        mock_reports_services['report'].get_report_stats.assert_called_once()
    
    def test_get_dashboard_summary_success(self, reports_client, mock_reports_services):
        """Test successful dashboard summary retrieval."""
        # Setup
        mock_summary = {
            'reports': {
                'total': 150,
                'completed': 120,
                'this_month': 25
            },
            'dashboards': {
                'total': 10,
                'active': 8,
                'public': 3
            },
            'kpi': {
                'total': 25,
                'active': 20,
                'on_track': 15
            },
            'exports': {
                'total': 50,
                'completed': 45,
                'this_month': 8
            }
        }
        
        mock_reports_services['combined'].get_dashboard_summary.return_value = mock_summary
        
        # Execute
        response = reports_client.get(
            '/api/reports/dashboard',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert 'reports' in data
        assert 'dashboards' in data
        assert 'kpi' in data
        assert 'exports' in data
        
        mock_reports_services['combined'].get_dashboard_summary.assert_called_once()


class TestReportsErrors:
    """Test reports API error handling."""
    
    def test_create_report_validation_error(self, reports_client, mock_reports_services):
        """Test report creation with validation error."""
        # Setup - invalid data
        report_data = {
            'name': '',  # Empty name should fail validation
            'report_type': 'invalid_type',  # Invalid report type
            'export_format': 'invalid_format',  # Invalid export format
            'parameters': 'invalid_json'  # Should be object, not string
        }
        
        # Execute
        response = reports_client.post(
            '/api/reports/requests',
            json=report_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_get_report_not_found(self, reports_client, mock_reports_services):
        """Test getting non-existent report."""
        # Setup
        report_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_reports_services['report'].get_report_request_by_id.return_value = None
        
        # Execute
        response = reports_client.get(
            f'/api/reports/requests/{report_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data
        assert 'not found' in data['error'].lower()
    
    def test_unauthorized_access(self, reports_client):
        """Test unauthorized access to reports endpoints."""
        # Execute
        response = reports_client.get('/api/reports/requests')
        
        # Assert
        assert response.status_code == 401
    
    def test_service_error_handling(self, reports_client, mock_reports_services):
        """Test handling of service layer errors."""
        # Setup
        mock_reports_services['report'].search_report_requests.side_effect = Exception("Database error")
        
        # Execute
        response = reports_client.get(
            '/api/reports/requests',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 500
        data = response.get_json()
        assert 'error' in data
    
    def test_invalid_date_range(self, reports_client):
        """Test report generation with invalid date range."""
        # Setup
        financial_data = {
            'report_type': 'revenue',
            'period_start': '2024-01-31',  # End date before start date
            'period_end': '2024-01-01',
            'group_by': 'month'
        }
        
        # Execute
        response = reports_client.post(
            '/api/reports/financial',
            json=financial_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'date range' in data['error'].lower()
    
    def test_kpi_calculation_error(self, reports_client, mock_reports_services):
        """Test KPI calculation with error."""
        # Setup
        kpi_id = '123e4567-e89b-12d3-a456-426614174000'
        from solmaior_backend.services.base import ValidationError
        mock_reports_services['kpi'].calculate_kpi_value.side_effect = ValidationError("Invalid KPI formula")
        
        # Execute
        response = reports_client.post(
            f'/api/reports/kpi/{kpi_id}/calculate',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'formula' in data['error'].lower()
    
    def test_export_download_not_ready(self, reports_client, mock_reports_services):
        """Test downloading export that's not ready."""
        # Setup
        export_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_export = Mock()
        mock_export.id = export_id
        mock_export.status = 'pending'  # Not completed
        mock_export.download_url = None
        
        mock_reports_services['export'].get_export_by_id.return_value = mock_export
        
        # Execute
        response = reports_client.get(
            f'/api/reports/export/{export_id}/download',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'not ready' in data['error'].lower()
