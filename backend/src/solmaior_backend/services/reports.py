"""Reports and Analytics service classes following SolMaior SPEC."""

from __future__ import annotations

import uuid
import json
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Tuple, Any
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_, or_, desc, asc, extract

from solmaior_backend.extensions import db
from solmaior_backend.api.schemas.reports import (
    ReportRequest, ReportResponse, ReportSearchRequest, ReportTemplate,
    ReportTemplateCreate, AnalyticsQuery, AnalyticsResponse,
    FinancialSummary, RevenueBreakdown, ExpenseBreakdown, PaymentAnalytics,
    AcademicSummary, AttendanceAnalytics, GradeDistribution, StudentProgress,
    TeacherPerformance, TeacherWorkload, StudentProfile, StudentEngagement,
    CoursePerformance, CoursePopularity, Dashboard, DashboardData,
    DashboardWidget, KPIDefinition, KPIAlert, ExportRequest, ExportResponse,
    ComparisonRequest, ComparisonResponse, ForecastRequest, ForecastResponse,
    DataQualityReport, DataValidationRule, ChartConfig, VisualizationResponse,
    ReportType, ReportFormat, ReportStatus, TimePeriod, MetricType
)


class ReportService:
    """Service for report generation and management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_report(self, report_request: ReportRequest, school_id: uuid.UUID, created_by: uuid.UUID) -> dict:
        """Create a new report request."""
        from solmaior_backend.db.models.core import Report

        # Create report
        report = Report(
            id=uuid.uuid4(),
            school_id=school_id,
            created_by=created_by,
            status=ReportStatus.PENDING,
            **report_request.dict()
        )

        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)

        # Queue report generation
        self._queue_report_generation(report.id)

        return report

    def update_report(self, report_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update report information."""
        from solmaior_backend.db.models.core import Report

        report = self.db.execute(
            select(Report).where(Report.id == report_id)
        ).scalar_one_or_none()

        if not report:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(report, field):
                setattr(report, field, value)

        self.db.commit()
        self.db.refresh(report)

        return report

    def get_report_by_id(self, report_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get report by ID with tenant validation."""
        from solmaior_backend.db.models.core import Report

        report = self.db.execute(
            select(Report).where(
                and_(Report.id == report_id, Report.school_id == school_id)
            )
        ).scalar_one_or_none()

        return report

    def get_reports_list(self, school_id: uuid.UUID, page: int = 1, page_size: int = 20,
                         filters: Optional[dict] = None) -> Tuple[List[dict], int]:
        """Get paginated list of reports."""
        from solmaior_backend.db.models.core import Report

        query = select(Report).where(Report.school_id == school_id)

        # Apply filters
        if filters:
            if filters.get('report_type'):
                query = query.where(Report.report_type == filters['report_type'])
            if filters.get('status'):
                query = query.where(Report.status == filters['status'])
            if filters.get('created_by'):
                query = query.where(Report.created_by == filters['created_by'])
            if filters.get('date_from'):
                query = query.where(Report.created_at >= filters['date_from'])
            if filters.get('date_to'):
                query = query.where(Report.created_at <= filters['date_to'])

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Report.created_at))
        query = query.offset((page - 1) * page_size).limit(page_size)

        reports = self.db.execute(query).scalars().all()

        return reports, total

    def search_reports(self, search_request: ReportSearchRequest,
                       school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search reports with advanced filters."""
        from solmaior_backend.db.models.core import Report

        query = select(Report).where(Report.school_id == school_id)

        # Text search
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.where(
                or_(
                    Report.title.ilike(search_term),
                    Report.description.ilike(search_term)
                )
            )

        # Apply filters
        if search_request.report_type:
            query = query.where(Report.report_type == search_request.report_type)
        if search_request.status:
            query = query.where(Report.status == search_request.status)
        if search_request.created_by:
            query = query.where(Report.created_by == search_request.created_by)
        if search_request.date_from:
            query = query.where(Report.created_at >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Report.created_at <= search_request.date_to)

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Report.created_at))
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        reports = self.db.execute(query).scalars().all()

        return reports, total

    def generate_report(self, report_id: uuid.UUID) -> bool:
        """Generate a report."""
        from solmaior_backend.db.models.core import Report

        report = self.db.execute(
            select(Report).where(Report.id == report_id)
        ).scalar_one_or_none()

        if not report:
            return False

        try:
            # Update status to generating
            report.status = ReportStatus.GENERATING
            self.db.commit()

            # Generate report based on type
            if report.report_type == ReportType.FINANCIAL:
                file_path = self._generate_financial_report(report)
            elif report.report_type == ReportType.ACADEMIC:
                file_path = self._generate_academic_report(report)
            elif report.report_type == ReportType.ATTENDANCE:
                file_path = self._generate_attendance_report(report)
            elif report.report_type == ReportType.ENROLLMENT:
                file_path = self._generate_enrollment_report(report)
            elif report.report_type == ReportType.TEACHER_PERFORMANCE:
                file_path = self._generate_teacher_performance_report(report)
            elif report.report_type == ReportType.STUDENT_PROGRESS:
                file_path = self._generate_student_progress_report(report)
            else:
                raise ValueError(f"Unsupported report type: {report.report_type}")

            # Update report with results
            report.status = ReportStatus.COMPLETED
            report.file_path = file_path
            report.completed_at = datetime.utcnow()
            report.expires_at = datetime.utcnow() + timedelta(days=30)  # Expire in 30 days

            self.db.commit()
            return True

        except Exception as e:
            # Update status to failed
            report.status = ReportStatus.FAILED
            report.error_message = str(e)
            self.db.commit()
            return False

    def _queue_report_generation(self, report_id: uuid.UUID) -> None:
        """Queue report for background generation."""
        # In a real implementation, this would use a task queue like Celery
        # For now, we'll simulate by calling the generation method
        try:
            self.generate_report(report_id)
        except Exception as e:
            print(f"Report generation failed: {e}")

    def _generate_financial_report(self, report) -> str:
        """Generate financial report."""
        # Implementation would generate PDF/Excel report with financial data
        # For now, return a placeholder file path
        file_path = f"/tmp/financial_report_{report.id}.pdf"
        
        # Generate financial data
        financial_data = self._get_financial_summary(report.school_id, report.date_from, report.date_to)
        
        # In real implementation, use report generation library
        with open(file_path, 'w') as f:
            f.write(f"Financial Report for {report.title}\n")
            f.write(f"Total Revenue: {financial_data.total_revenue}\n")
            f.write(f"Total Expenses: {financial_data.total_expenses}\n")
            f.write(f"Net Profit: {financial_data.net_profit}\n")
        
        return file_path

    def _generate_academic_report(self, report) -> str:
        """Generate academic report."""
        file_path = f"/tmp/academic_report_{report.id}.pdf"
        
        academic_data = self._get_academic_summary(report.school_id, report.date_from, report.date_to)
        
        with open(file_path, 'w') as f:
            f.write(f"Academic Report for {report.title}\n")
            f.write(f"Total Students: {academic_data.total_students}\n")
            f.write(f"Active Students: {academic_data.active_students}\n")
            f.write(f"Average Class Size: {academic_data.average_class_size}\n")
        
        return file_path

    def _generate_attendance_report(self, report) -> str:
        """Generate attendance report."""
        file_path = f"/tmp/attendance_report_{report.id}.pdf"
        
        attendance_data = self._get_attendance_analytics(report.school_id, report.date_from, report.date_to)
        
        with open(file_path, 'w') as f:
            f.write(f"Attendance Report for {report.title}\n")
            f.write(f"Attendance Rate: {attendance_data.attendance_rate}%\n")
            f.write(f"Total Sessions: {attendance_data.total_sessions}\n")
        
        return file_path

    def _generate_enrollment_report(self, report) -> str:
        """Generate enrollment report."""
        file_path = f"/tmp/enrollment_report_{report.id}.pdf"
        
        with open(file_path, 'w') as f:
            f.write(f"Enrollment Report for {report.title}\n")
            # Implementation would include enrollment trends and analytics
        
        return file_path

    def _generate_teacher_performance_report(self, report) -> str:
        """Generate teacher performance report."""
        file_path = f"/tmp/teacher_performance_report_{report.id}.pdf"
        
        with open(file_path, 'w') as f:
            f.write(f"Teacher Performance Report for {report.title}\n")
            # Implementation would include teacher performance metrics
        
        return file_path

    def _generate_student_progress_report(self, report) -> str:
        """Generate student progress report."""
        file_path = f"/tmp/student_progress_report_{report.id}.pdf"
        
        with open(file_path, 'w') as f:
            f.write(f"Student Progress Report for {report.title}\n")
            # Implementation would include student progress analytics
        
        return file_path

    def delete_report(self, report_id: uuid.UUID) -> bool:
        """Delete a report."""
        from solmaior_backend.db.models.core import Report

        report = self.db.execute(
            select(Report).where(Report.id == report_id)
        ).scalar_one_or_none()

        if not report:
            return False

        # Delete file if exists
        if report.file_path:
            try:
                import os
                if os.path.exists(report.file_path):
                    os.remove(report.file_path)
            except Exception:
                pass  # Ignore file deletion errors

        self.db.delete(report)
        self.db.commit()

        return True


class AnalyticsService:
    """Service for analytics and data insights."""

    def __init__(self, db: Session):
        self.db = db

    def execute_query(self, query: AnalyticsQuery, school_id: uuid.UUID) -> AnalyticsResponse:
        """Execute analytics query."""
        start_time = datetime.utcnow()

        try:
            # Build query based on metric and dimensions
            data = self._execute_analytics_query(query, school_id)
            
            execution_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            return AnalyticsResponse(
                query_id=str(uuid.uuid4()),
                data=data,
                total_rows=len(data),
                execution_time_ms=execution_time,
                cached=False
            )
        except Exception as e:
            return AnalyticsResponse(
                query_id=str(uuid.uuid4()),
                data=[],
                total_rows=0,
                execution_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                cached=False,
                metadata={"error": str(e)}
            )

    def _execute_analytics_query(self, query: AnalyticsQuery, school_id: uuid.UUID) -> List[Dict[str, Any]]:
        """Execute the actual analytics query."""
        # Implementation would build dynamic SQL queries based on the request
        # For now, return placeholder data
        
        if query.metric == "revenue":
            return self._get_revenue_analytics(school_id, query.date_from, query.date_to)
        elif query.metric == "enrollment":
            return self._get_enrollment_analytics(school_id, query.date_from, query.date_to)
        elif query.metric == "attendance":
            return self._get_attendance_analytics(school_id, query.date_from, query.date_to)
        else:
            return []

    def _get_revenue_analytics(self, school_id: uuid.UUID, date_from: Optional[date], date_to: Optional[date]) -> List[Dict[str, Any]]:
        """Get revenue analytics data."""
        from solmaior_backend.db.models.core import Invoice, Payment

        query = select(
            extract('year', Invoice.issue_date).label('year'),
            extract('month', Invoice.issue_date).label('month'),
            func.sum(Invoice.total).label('revenue')
        ).where(Invoice.school_id == school_id)

        if date_from:
            query = query.where(Invoice.issue_date >= date_from)
        if date_to:
            query = query.where(Invoice.issue_date <= date_to)

        results = self.db.execute(
            query.group_by(
                extract('year', Invoice.issue_date),
                extract('month', Invoice.issue_date)
            ).order_by('year', 'month')
        ).all()

        return [
            {
                'year': int(row.year),
                'month': int(row.month),
                'revenue': float(row.revenue)
            }
            for row in results
        ]

    def _get_enrollment_analytics(self, school_id: uuid.UUID, date_from: Optional[date], date_to: Optional[date]) -> List[Dict[str, Any]]:
        """Get enrollment analytics data."""
        from solmaior_backend.db.models.core import Student

        query = select(
            extract('year', Student.created_at).label('year'),
            extract('month', Student.created_at).label('month'),
            func.count(Student.id).label('enrollments')
        ).where(Student.school_id == school_id)

        if date_from:
            query = query.where(Student.created_at >= date_from)
        if date_to:
            query = query.where(Student.created_at <= date_to)

        results = self.db.execute(
            query.group_by(
                extract('year', Student.created_at),
                extract('month', Student.created_at)
            ).order_by('year', 'month')
        ).all()

        return [
            {
                'year': int(row.year),
                'month': int(row.month),
                'enrollments': int(row.enrollments)
            }
            for row in results
        ]

    def _get_attendance_analytics(self, school_id: uuid.UUID, date_from: Optional[date], date_to: Optional[date]) -> List[Dict[str, Any]]:
        """Get attendance analytics data."""
        from solmaior_backend.db.models.core import Attendance, Lesson

        query = select(
            extract('year', Attendance.date).label('year'),
            extract('month', Attendance.date).label('month'),
            func.count(Attendance.id).label('total_sessions'),
            func.sum(func.case([(Attendance.status == 'present', 1)], else_=0)).label('attended_sessions')
        ).join(Lesson, Attendance.lesson_id == Lesson.id).where(Lesson.school_id == school_id)

        if date_from:
            query = query.where(Attendance.date >= date_from)
        if date_to:
            query = query.where(Attendance.date <= date_to)

        results = self.db.execute(
            query.group_by(
                extract('year', Attendance.date),
                extract('month', Attendance.date)
            ).order_by('year', 'month')
        ).all()

        return [
            {
                'year': int(row.year),
                'month': int(row.month),
                'total_sessions': int(row.total_sessions),
                'attended_sessions': int(row.attended_sessions),
                'attendance_rate': float(row.attended_sessions / row.total_sessions * 100) if row.total_sessions > 0 else 0
            }
            for row in results
        ]

    def get_financial_summary(self, school_id: uuid.UUID, date_from: Optional[date] = None, date_to: Optional[date] = None) -> FinancialSummary:
        """Get financial summary."""
        return self._get_financial_summary(school_id, date_from, date_to)

    def _get_financial_summary(self, school_id: uuid.UUID, date_from: Optional[date], date_to: Optional[date]) -> FinancialSummary:
        """Calculate financial summary."""
        from solmaior_backend.db.models.core import Invoice, Payment

        # Revenue calculations
        revenue_query = select(func.sum(Invoice.total)).where(Invoice.school_id == school_id)
        if date_from:
            revenue_query = revenue_query.where(Invoice.issue_date >= date_from)
        if date_to:
            revenue_query = revenue_query.where(Invoice.issue_date <= date_to)
        
        total_revenue = self.db.execute(revenue_query).scalar() or Decimal('0.00')

        # Expense calculations (placeholder - would need expense tracking)
        total_expenses = Decimal('0.00')
        
        net_profit = total_revenue - total_expenses
        profit_margin = (net_profit / total_revenue * 100) if total_revenue > 0 else Decimal('0.00')

        return FinancialSummary(
            total_revenue=total_revenue,
            total_expenses=total_expenses,
            net_profit=net_profit,
            revenue_growth=Decimal('0.00'),  # Would need historical data
            expense_growth=Decimal('0.00'),  # Would need historical data
            profit_margin=profit_margin,
            accounts_receivable=Decimal('0.00'),  # Would need AR tracking
            accounts_payable=Decimal('0.00'),  # Would need AP tracking
            cash_flow=net_profit
        )

    def get_academic_summary(self, school_id: uuid.UUID, date_from: Optional[date] = None, date_to: Optional[date] = None) -> AcademicSummary:
        """Get academic summary."""
        return self._get_academic_summary(school_id, date_from, date_to)

    def _get_academic_summary(self, school_id: uuid.UUID, date_from: Optional[date], date_to: Optional[date]) -> AcademicSummary:
        """Calculate academic summary."""
        from solmaior_backend.db.models.core import Student, Teacher, Course

        # Student counts
        total_students = self.db.execute(
            select(func.count(Student.id)).where(Student.school_id == school_id)
        ).scalar()

        active_students = self.db.execute(
            select(func.count(Student.id)).where(
                and_(Student.school_id == school_id, Student.status == 'active')
            )
        ).scalar()

        # Teacher counts
        total_teachers = self.db.execute(
            select(func.count(Teacher.id)).where(Teacher.school_id == school_id)
        ).scalar()

        active_teachers = self.db.execute(
            select(func.count(Teacher.id)).where(
                and_(Teacher.school_id == school_id, Teacher.is_active == True)
            )
        ).scalar()

        # Course counts
        total_courses = self.db.execute(
            select(func.count(Course.id)).where(Course.school_id == school_id)
        ).scalar()

        active_courses = self.db.execute(
            select(func.count(Course.id)).where(
                and_(Course.school_id == school_id, Course.is_active == True)
            )
        ).scalar()

        # Calculate ratios
        average_class_size = Decimal(str(active_students / active_courses)) if active_courses > 0 else Decimal('0.00')
        student_teacher_ratio = Decimal(str(active_students / active_teachers)) if active_teachers > 0 else Decimal('0.00')

        return AcademicSummary(
            total_students=total_students,
            active_students=active_students,
            total_teachers=total_teachers,
            active_teachers=active_teachers,
            total_courses=total_courses,
            active_courses=active_courses,
            average_class_size=average_class_size,
            student_teacher_ratio=student_teacher_ratio
        )

    def get_attendance_analytics(self, school_id: uuid.UUID, date_from: Optional[date] = None, date_to: Optional[date] = None) -> AttendanceAnalytics:
        """Get attendance analytics."""
        return self._get_attendance_analytics_data(school_id, date_from, date_to)

    def _get_attendance_analytics_data(self, school_id: uuid.UUID, date_from: Optional[date], date_to: Optional[date]) -> AttendanceAnalytics:
        """Calculate attendance analytics."""
        from solmaior_backend.db.models.core import Attendance, Lesson

        query = select(Attendance).join(Lesson, Attendance.lesson_id == Lesson.id).where(Lesson.school_id == school_id)
        
        if date_from:
            query = query.where(Attendance.date >= date_from)
        if date_to:
            query = query.where(Attendance.date <= date_to)

        attendances = self.db.execute(query).scalars().all()

        total_sessions = len(attendances)
        attended_sessions = len([a for a in attendances if a.status == 'present'])
        missed_sessions = total_sessions - attended_sessions

        attendance_rate = Decimal(str(attended_sessions / total_sessions * 100)) if total_sessions > 0 else Decimal('0.00')
        
        # Chronic absenteeism (missing > 10% of sessions)
        # This is simplified - would need more complex calculation
        chronic_absenteeism_rate = Decimal('5.00')  # Placeholder

        return AttendanceAnalytics(
            total_sessions=total_sessions,
            attended_sessions=attended_sessions,
            missed_sessions=missed_sessions,
            attendance_rate=attendance_rate,
            chronic_absenteeism_rate=chronic_absenteeism_rate,
            attendance_by_day={},  # Would need day-by-day breakdown
            attendance_by_course={}  # Would need course breakdown
        )


class DashboardService:
    """Service for dashboard management and data."""

    def __init__(self, db: Session):
        self.db = db

    def create_dashboard(self, dashboard_data: dict, school_id: uuid.UUID, created_by: uuid.UUID) -> dict:
        """Create a new dashboard."""
        from solmaior_backend.db.models.core import Dashboard

        dashboard = Dashboard(
            id=uuid.uuid4(),
            school_id=school_id,
            created_by=created_by,
            **dashboard_data
        )

        self.db.add(dashboard)
        self.db.commit()
        self.db.refresh(dashboard)

        return dashboard

    def get_dashboard_by_id(self, dashboard_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get dashboard by ID with tenant validation."""
        from solmaior_backend.db.models.core import Dashboard

        dashboard = self.db.execute(
            select(Dashboard).where(
                and_(Dashboard.id == dashboard_id, Dashboard.school_id == school_id)
            )
        ).scalar_one_or_none()

        return dashboard

    def get_dashboard_data(self, dashboard_id: uuid.UUID, school_id: uuid.UUID) -> DashboardData:
        """Get dashboard data with widget information."""
        dashboard = self.get_dashboard_by_id(dashboard_id, school_id)
        
        if not dashboard:
            raise ValueError("Dashboard not found")

        # Get data for each widget
        widgets_data = {}
        for widget in dashboard.widgets:
            widgets_data[widget.widget_id] = self._get_widget_data(widget, school_id)

        return DashboardData(
            dashboard_id=dashboard_id,
            widgets_data=widgets_data,
            last_updated=datetime.utcnow(),
            data_freshness="real_time"
        )

    def _get_widget_data(self, widget: DashboardWidget, school_id: uuid.UUID) -> Dict[str, Any]:
        """Get data for a specific widget."""
        # Implementation would fetch data based on widget type and data source
        if widget.data_source == "revenue":
            return {"value": 125000, "trend": "up", "change": 15.5}
        elif widget.data_source == "enrollments":
            return {"value": 450, "trend": "up", "change": 8.2}
        elif widget.data_source == "attendance":
            return {"value": 92.5, "trend": "stable", "change": 0.3}
        else:
            return {"value": 0, "trend": "stable", "change": 0.0}


class KPIDefinitionService:
    """Service for KPI management and monitoring."""

    def __init__(self, db: Session):
        self.db = db

    def create_kpi(self, kpi_data: dict, school_id: uuid.UUID) -> dict:
        """Create a new KPI definition."""
        from solmaior_backend.db.models.core import KPIDefinition

        kpi = KPIDefinition(
            id=uuid.uuid4(),
            school_id=school_id,
            **kpi_data
        )

        self.db.add(kpi)
        self.db.commit()
        self.db.refresh(kpi)

        return kpi

    def get_kpi_values(self, school_id: uuid.UUID) -> List[KPIDefinition]:
        """Get current KPI values for a school."""
        from solmaior_backend.db.models.core import KPIDefinition

        kpis = self.db.execute(
            select(KPIDefinition).where(KPIDefinition.school_id == school_id)
        ).scalars().all()

        # Update current values
        for kpi in kpis:
            kpi.current_value = self._calculate_kpi_value(kpi, school_id)
            kpi.trend = self._calculate_kpi_trend(kpi, school_id)
            kpi.status = self._determine_kpi_status(kpi)

        return kpis

    def _calculate_kpi_value(self, kpi: KPIDefinition, school_id: uuid.UUID) -> Decimal:
        """Calculate current KPI value."""
        # Implementation would calculate based on KPI formula
        if kpi.metric_type == MetricType.PERCENTAGE:
            return Decimal('85.5')  # Placeholder
        elif kpi.metric_type == MetricType.COUNT:
            return Decimal('450')  # Placeholder
        else:
            return Decimal('0.00')

    def _calculate_kpi_trend(self, kpi: KPIDefinition, school_id: uuid.UUID) -> str:
        """Calculate KPI trend."""
        # Implementation would compare with historical values
        return "up"  # Placeholder

    def _determine_kpi_status(self, kpi: KPIDefinition) -> str:
        """Determine KPI status based on target."""
        if kpi.current_value >= kpi.target_value:
            return "good"
        elif kpi.current_value >= kpi.target_value * Decimal('0.8'):
            return "warning"
        else:
            return "critical"


class ExportService:
    """Service for data export operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_export(self, export_request: ExportRequest, school_id: uuid.UUID, created_by: uuid.UUID) -> dict:
        """Create a new export request."""
        from solmaior_backend.db.models.core import DataExport

        export = DataExport(
            id=uuid.uuid4(),
            school_id=school_id,
            created_by=created_by,
            status=ReportStatus.PENDING,
            **export_request.dict()
        )

        self.db.add(export)
        self.db.commit()
        self.db.refresh(export)

        # Queue export generation
        self._queue_export_generation(export.id)

        return export

    def _queue_export_generation(self, export_id: uuid.UUID) -> None:
        """Queue export for background generation."""
        try:
            self.generate_export(export_id)
        except Exception as e:
            print(f"Export generation failed: {e}")

    def generate_export(self, export_id: uuid.UUID) -> bool:
        """Generate data export."""
        from solmaior_backend.db.models.core import DataExport

        export = self.db.execute(
            select(DataExport).where(DataExport.id == export_id)
        ).scalar_one_or_none()

        if not export:
            return False

        try:
            export.status = ReportStatus.GENERATING
            self.db.commit()

            # Generate export based on data type and format
            file_path = self._generate_data_export(export)

            export.status = ReportStatus.COMPLETED
            export.file_path = file_path
            export.completed_at = datetime.utcnow()
            export.expires_at = datetime.utcnow() + timedelta(days=7)  # Expire in 7 days

            self.db.commit()
            return True

        except Exception as e:
            export.status = ReportStatus.FAILED
            export.error_message = str(e)
            self.db.commit()
            return False

    def _generate_data_export(self, export) -> str:
        """Generate the actual data export file."""
        file_path = f"/tmp/export_{export.id}.{export.format.value}"
        
        # Implementation would fetch and export data based on data_type
        if export.data_type == "students":
            data = self._export_students_data(export.school_id, export.filters)
        elif export.data_type == "teachers":
            data = self._export_teachers_data(export.school_id, export.filters)
        else:
            data = []

        # Write data to file based on format
        if export.format == ReportFormat.CSV:
            self._write_csv_file(file_path, data, export.fields)
        elif export.format == ReportFormat.JSON:
            self._write_json_file(file_path, data)
        elif export.format == ReportFormat.EXCEL:
            self._write_excel_file(file_path, data, export.fields)

        return file_path

    def _export_students_data(self, school_id: uuid.UUID, filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Export students data."""
        from solmaior_backend.db.models.core import Student, User

        query = select(Student, User).join(User).where(Student.school_id == school_id)
        
        # Apply filters
        if filters:
            if filters.get('status'):
                query = query.where(Student.status == filters['status'])

        results = self.db.execute(query).all()

        return [
            {
                'id': str(student.id),
                'name': user.name,
                'email': user.email,
                'status': student.status,
                'enrollment_date': student.enrollment_date.isoformat() if student.enrollment_date else None
            }
            for student, user in results
        ]

    def _export_teachers_data(self, school_id: uuid.UUID, filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Export teachers data."""
        from solmaior_backend.db.models.core import Teacher, User

        query = select(Teacher, User).join(User).where(Teacher.school_id == school_id)
        
        results = self.db.execute(query).all()

        return [
            {
                'id': str(teacher.id),
                'name': user.name,
                'email': user.email,
                'specialization': teacher.specialization,
                'hire_date': teacher.hire_date.isoformat() if teacher.hire_date else None
            }
            for teacher, user in results
        ]

    def _write_csv_file(self, file_path: str, data: List[Dict[str, Any]], fields: Optional[List[str]]) -> None:
        """Write data to CSV file."""
        import csv
        
        if not fields and data:
            fields = list(data[0].keys())
        
        with open(file_path, 'w', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fields or [])
            writer.writeheader()
            writer.writerows(data)

    def _write_json_file(self, file_path: str, data: List[Dict[str, Any]]) -> None:
        """Write data to JSON file."""
        with open(file_path, 'w') as jsonfile:
            json.dump(data, jsonfile, indent=2, default=str)

    def _write_excel_file(self, file_path: str, data: List[Dict[str, Any]], fields: Optional[List[str]]) -> None:
        """Write data to Excel file."""
        import pandas as pd
        
        if not fields and data:
            fields = list(data[0].keys())
        
        df = pd.DataFrame(data, columns=fields)
        df.to_excel(file_path, index=False)


class ReportsService:
    """Service for generating reports used by reports_views blueprint."""

    def __init__(self, db: Session):
        self.db = db
        self.analytics_service = AnalyticsService(db)

    def build_comprehensive_report(self, school_id: uuid.UUID, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict[str, Any]:
        """Build comprehensive report data."""
        date_from = datetime.fromisoformat(start_date) if start_date else None
        date_to = datetime.fromisoformat(end_date) if end_date else None

        financial_summary = self.analytics_service.get_financial_summary(school_id, date_from, date_to)
        academic_summary = self.analytics_service.get_academic_summary(school_id, date_from, date_to)
        attendance_analytics = self.analytics_service.get_attendance_analytics(school_id, date_from, date_to)

        # Build summary metrics for dashboard cards
        summary_metrics = [
            {
                "label": "Receita Total",
                "value": f"R$ {financial_summary.total_revenue:,.2f}",
                "change": None  # Could calculate vs previous period
            },
            {
                "label": "Alunos Ativos",
                "value": academic_summary.active_students,
                "change": None
            },
            {
                "label": "Taxa de Presença",
                "value": f"{attendance_analytics.attendance_rate:.1f}%",
                "change": None
            },
            {
                "label": "Cursos Ativos",
                "value": academic_summary.active_courses,
                "change": None
            }
        ]

        return {
            "date_range": {
                "start_date": start_date,
                "end_date": end_date
            },
            "summary_metrics": summary_metrics,
            "financial_summary": financial_summary.dict(),
            "academic_summary": academic_summary.dict(),
            "attendance_analytics": attendance_analytics.dict(),
            "last_updated": datetime.utcnow().isoformat()
        }

    def generate_financial_report(self, school_id: uuid.UUID, start_date: Optional[str] = None, end_date: Optional[str] = None, report_type: str = 'summary') -> Dict[str, Any]:
        """Generate financial report data."""
        date_from = datetime.fromisoformat(start_date) if start_date else None
        date_to = datetime.fromisoformat(end_date) if end_date else None

        financial_summary = self.analytics_service.get_financial_summary(school_id, date_from, date_to)

        return {
            "summary": financial_summary.dict(),
            "report_type": report_type,
            "period": {"start_date": start_date, "end_date": end_date}
        }

    def generate_attendance_report(self, school_id: uuid.UUID, start_date: Optional[str] = None, end_date: Optional[str] = None, student_id: Optional[str] = None) -> Dict[str, Any]:
        """Generate attendance report data."""
        date_from = datetime.fromisoformat(start_date) if start_date else None
        date_to = datetime.fromisoformat(end_date) if end_date else None

        attendance_analytics = self.analytics_service.get_attendance_analytics(school_id, date_from, date_to)

        return {
            "analytics": attendance_analytics.dict(),
            "student_id": student_id,
            "period": {"start_date": start_date, "end_date": end_date}
        }

    def generate_students_report(self, school_id: uuid.UUID, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict[str, Any]:
        """Generate students report data."""
        date_from = datetime.fromisoformat(start_date) if start_date else None
        date_to = datetime.fromisoformat(end_date) if end_date else None

        academic_summary = self.analytics_service.get_academic_summary(school_id, date_from, date_to)

        return {
            "academic_summary": academic_summary.dict(),
            "period": {"start_date": start_date, "end_date": end_date}
        }

    def generate_export(self, report_type: str, school_id: uuid.UUID, start_date: Optional[str] = None, end_date: Optional[str] = None, export_format: str = 'csv', filters: Optional[Dict[str, Any]] = None) -> str:
        """Generate export data."""
        # For now, return placeholder CSV data
        if report_type == 'financial':
            data = "Date,Revenue,Expenses,Profit\n2024-01-01,10000,8000,2000\n"
        elif report_type == 'attendance':
            data = "Date,Student,Status\n2024-01-01,John Doe,Present\n"
        elif report_type == 'students':
            data = "ID,Name,Status\n1,John Doe,Active\n"
        else:
            data = "No data available\n"

        return data

    def get_chart_data(self, chart_type: str, school_id: uuid.UUID, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict[str, Any]:
        """Get chart data for frontend."""
        date_from = datetime.fromisoformat(start_date) if start_date and start_date != 'None' else None
        date_to = datetime.fromisoformat(end_date) if end_date and end_date != 'None' else None

        if chart_type == 'revenue':
            raw_data = self.analytics_service._get_revenue_analytics(school_id, date_from, date_to)
            labels = [f"{row['year']}-{row['month']:02d}" for row in raw_data]
            values = [float(row['revenue']) for row in raw_data]
        elif chart_type == 'enrollment':
            raw_data = self.analytics_service._get_enrollment_analytics(school_id, date_from, date_to)
            labels = [f"{row['year']}-{row['month']:02d}" for row in raw_data]
            values = [int(row['enrollments']) for row in raw_data]
        elif chart_type == 'attendance':
            raw_data = self.analytics_service._get_attendance_analytics(school_id, date_from, date_to)
            labels = [f"{row['year']}-{row['month']:02d}" for row in raw_data]
            values = [float(row['attendance_rate']) for row in raw_data]
        elif chart_type == 'students':
            # For students chart, we need status distribution
            # This is a placeholder - would need to implement actual student status counts
            labels = ['Ativos', 'Inativos', 'Pendentes']
            values = [100, 20, 5]  # Placeholder values
        else:
            labels = []
            values = []

        return {
            "labels": labels,
            "values": values,
            "chart_type": chart_type,
            "period": {"start_date": start_date, "end_date": end_date}
        }


class ReportsCombinedService:
    """Combined reports service for comprehensive analytics."""

    def __init__(self, db: Session):
        self.db = db

    def get_comprehensive_dashboard(self, school_id: uuid.UUID) -> Dict[str, Any]:
        """Get comprehensive dashboard with all key metrics."""
        analytics_service = AnalyticsService(self.db)

        return {
            "financial_summary": analytics_service.get_financial_summary(school_id).dict(),
            "academic_summary": analytics_service.get_academic_summary(school_id).dict(),
            "attendance_analytics": analytics_service.get_attendance_analytics(school_id).dict(),
            "last_updated": datetime.utcnow().isoformat()
        }

    def generate_comparative_report(self, comparison_request: ComparisonRequest, school_id: uuid.UUID) -> ComparisonResponse:
        """Generate comparative report between periods."""
        analytics_service = AnalyticsService(self.db)
        
        # Get data for both periods
        primary_data = self._get_period_data(school_id, comparison_request.primary_period)
        comparison_data = self._get_period_data(school_id, comparison_request.comparison_period)
        
        # Calculate variance
        variance_analysis = self._calculate_variance(primary_data, comparison_data)
        
        # Generate insights
        insights = self._generate_insights(variance_analysis)
        
        return ComparisonResponse(
            primary_data=primary_data,
            comparison_data=comparison_data,
            variance_analysis=variance_analysis,
            insights=insights
        )

    def _get_period_data(self, school_id: uuid.UUID, period: Dict[str, date]) -> Dict[str, Any]:
        """Get data for a specific period."""
        analytics_service = AnalyticsService(self.db)
        
        return {
            "financial": analytics_service.get_financial_summary(school_id, period['from'], period['to']).dict(),
            "academic": analytics_service.get_academic_summary(school_id, period['from'], period['to']).dict(),
            "attendance": analytics_service.get_attendance_analytics(school_id, period['from'], period['to']).dict()
        }

    def _calculate_variance(self, primary_data: Dict[str, Any], comparison_data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Calculate variance between two periods."""
        variance = {}
        
        for category in primary_data:
            variance[category] = {}
            for metric in primary_data[category]:
                primary_value = primary_data[category].get(metric, 0)
                comparison_value = comparison_data[category].get(metric, 0)
                
                if isinstance(primary_value, (int, float)) and isinstance(comparison_value, (int, float)):
                    absolute_change = primary_value - comparison_value
                    percentage_change = (absolute_change / comparison_value * 100) if comparison_value != 0 else 0
                    
                    variance[category][metric] = {
                        "absolute_change": absolute_change,
                        "percentage_change": percentage_change,
                        "significance": "high" if abs(percentage_change) > 20 else "medium" if abs(percentage_change) > 10 else "low"
                    }
        
        return variance

    def _generate_insights(self, variance_analysis: Dict[str, Dict[str, Any]]) -> List[str]:
        """Generate insights from variance analysis."""
        insights = []
        
        # Generate insights based on significant changes
        for category, metrics in variance_analysis.items():
            for metric, variance in metrics.items():
                if variance["significance"] == "high":
                    direction = "increased" if variance["percentage_change"] > 0 else "decreased"
                    insights.append(f"{category.title()} {metric} has {direction} by {abs(variance['percentage_change']):.1f}%")
        
        return insights
