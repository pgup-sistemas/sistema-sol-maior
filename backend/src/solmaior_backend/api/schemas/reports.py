"""Reports and Analytics module schemas following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, validator


class ReportType(str, Enum):
    """Report types."""
    FINANCIAL = "financial"
    ACADEMIC = "academic"
    ATTENDANCE = "attendance"
    ENROLLMENT = "enrollment"
    TEACHER_PERFORMANCE = "teacher_performance"
    STUDENT_PROGRESS = "student_progress"
    ROOM_UTILIZATION = "room_utilization"
    COURSE_ANALYTICS = "course_analytics"
    PAYMENT_ANALYTICS = "payment_analytics"
    COMMUNICATION_ANALYTICS = "communication_analytics"


class ReportFormat(str, Enum):
    """Report output formats."""
    PDF = "pdf"
    EXCEL = "excel"
    CSV = "csv"
    JSON = "json"


class ReportStatus(str, Enum):
    """Report generation status."""
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


class TimePeriod(str, Enum):
    """Time period types."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"
    CUSTOM = "custom"


class MetricType(str, Enum):
    """Metric types for analytics."""
    COUNT = "count"
    SUM = "sum"
    AVERAGE = "average"
    PERCENTAGE = "percentage"
    RATE = "rate"
    DURATION = "duration"
    RATIO = "ratio"


# Report Generation Schemas
class ReportRequest(BaseModel):
    """Report request schema."""
    report_type: ReportType
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=500)
    parameters: Dict[str, Any] = Field(default_factory=dict)
    format: ReportFormat = ReportFormat.PDF
    filters: Optional[Dict[str, Any]] = None
    time_period: TimePeriod = TimePeriod.MONTHLY
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    include_charts: bool = True
    include_detailed_data: bool = True
    email_recipients: Optional[List[str]] = None
    is_scheduled: bool = False
    schedule_frequency: Optional[str] = None  # cron expression

    @validator('date_to')
    def validate_date_range(cls, v, values):
        if 'date_from' in values and v and values['date_from'] and v <= values['date_from']:
            raise ValueError('date_to must be after date_from')
        return v


class ReportResponse(BaseModel):
    """Report response schema."""
    id: uuid.UUID
    school_id: uuid.UUID
    report_type: ReportType
    title: str
    description: Optional[str]
    parameters: Dict[str, Any]
    format: ReportFormat
    filters: Optional[Dict[str, Any]]
    time_period: TimePeriod
    date_from: Optional[date]
    date_to: Optional[date]
    status: ReportStatus
    file_path: Optional[str]
    file_size: Optional[int]
    download_url: Optional[str]
    expires_at: Optional[datetime]
    created_at: datetime
    completed_at: Optional[datetime]
    created_by: uuid.UUID
    error_message: Optional[str]

    class Config:
        from_attributes = True


# Financial Report Schemas
class FinancialSummary(BaseModel):
    """Financial summary data."""
    total_revenue: Decimal
    total_expenses: Decimal
    net_profit: Decimal
    revenue_growth: Decimal  # percentage
    expense_growth: Decimal  # percentage
    profit_margin: Decimal  # percentage
    accounts_receivable: Decimal
    accounts_payable: Decimal
    cash_flow: Decimal


class RevenueBreakdown(BaseModel):
    """Revenue breakdown by category."""
    tuition_revenue: Decimal
    enrollment_fees: Decimal
    material_sales: Decimal
    other_revenue: Decimal
    monthly_recurring_revenue: Decimal
    one_time_revenue: Decimal


class ExpenseBreakdown(BaseModel):
    """Expense breakdown by category."""
    teacher_salaries: Decimal
    administrative_costs: Decimal
    facility_costs: Decimal
    marketing_costs: Decimal
    technology_costs: Decimal
    other_expenses: Decimal


class PaymentAnalytics(BaseModel):
    """Payment analytics data."""
    total_payments: int
    successful_payments: int
    failed_payments: int
    refund_rate: Decimal
    average_payment_amount: Decimal
    payment_method_breakdown: Dict[str, int]
    late_payments: int
    overdue_amount: Decimal


# Academic Report Schemas
class AcademicSummary(BaseModel):
    """Academic performance summary."""
    total_students: int
    active_students: int
    total_teachers: int
    active_teachers: int
    total_courses: int
    active_courses: int
    average_class_size: Decimal
    student_teacher_ratio: Decimal


class AttendanceAnalytics(BaseModel):
    """Attendance analytics data."""
    total_sessions: int
    attended_sessions: int
    missed_sessions: int
    attendance_rate: Decimal
    chronic_absenteeism_rate: Decimal
    attendance_by_day: Dict[str, Decimal]
    attendance_by_course: Dict[str, Decimal]


class GradeDistribution(BaseModel):
    """Grade distribution analytics."""
    average_grade: Decimal
    grade_distribution: Dict[str, int]  # grade_range -> count
    passing_rate: Decimal
    excellence_rate: Decimal  # percentage of A grades
    improvement_rate: Decimal


class StudentProgress(BaseModel):
    """Student progress analytics."""
    students_on_track: int
    students_behind: int
    students_ahead: int
    average_completion_rate: Decimal
    dropout_rate: Decimal
    retention_rate: Decimal


# Teacher Performance Schemas
class TeacherPerformance(BaseModel):
    """Teacher performance metrics."""
    teacher_id: uuid.UUID
    teacher_name: str
    total_students: int
    average_attendance_rate: Decimal
    average_grade: Decimal
    student_satisfaction_score: Optional[Decimal]
    lesson_completion_rate: Decimal
    hours_taught: Decimal
    utilization_rate: Decimal


class TeacherWorkload(BaseModel):
    """Teacher workload analytics."""
    teacher_id: uuid.UUID
    teacher_name: str
    total_classes: int
    total_hours: Decimal
    preparation_hours: Decimal
    grading_hours: Decimal
    meeting_hours: Decimal
    total_workload: Decimal
    overtime_hours: Decimal


# Student Analytics Schemas
class StudentProfile(BaseModel):
    """Student profile analytics."""
    student_id: uuid.UUID
    student_name: str
    enrollment_date: date
    current_courses: int
    completed_courses: int
    average_grade: Decimal
    attendance_rate: Decimal
    payment_status: str
    last_activity: datetime
    risk_level: str  # low, medium, high


class StudentEngagement(BaseModel):
    """Student engagement metrics."""
    student_id: uuid.UUID
    login_frequency: int
    lesson_participation: Decimal
    homework_completion_rate: Decimal
    message_activity: int
    time_spent_on_platform: Decimal  # hours
    engagement_score: Decimal


# Course Analytics Schemas
class CoursePerformance(BaseModel):
    """Course performance analytics."""
    course_id: uuid.UUID
    course_name: str
    total_enrollments: int
    active_enrollments: int
    completion_rate: Decimal
    average_grade: Decimal
    dropout_rate: Decimal
    satisfaction_score: Optional[Decimal]
    revenue_generated: Decimal


class CoursePopularity(BaseModel):
    """Course popularity metrics."""
    course_id: uuid.UUID
    course_name: str
    enrollment_trend: Dict[str, int]  # month -> enrollments
    waitlist_count: int
    fill_rate: Decimal
    seasonal_demand: Dict[str, Decimal]


# Dashboard Schemas
class DashboardWidget(BaseModel):
    """Dashboard widget configuration."""
    widget_id: str
    widget_type: str
    title: str
    data_source: str
    filters: Optional[Dict[str, Any]] = None
    visualization_type: str  # chart, table, metric, etc.
    position: Dict[str, int]  # x, y, width, height
    refresh_interval: int  # seconds


class Dashboard(BaseModel):
    """Dashboard configuration."""
    id: uuid.UUID
    name: str
    description: Optional[str]
    widgets: List[DashboardWidget]
    layout: str  # grid, freeform
    is_default: bool = False
    is_public: bool = False
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


class DashboardData(BaseModel):
    """Dashboard data response."""
    dashboard_id: uuid.UUID
    widgets_data: Dict[str, Any]
    last_updated: datetime
    data_freshness: str  # real_time, hourly, daily


# Analytics Query Schemas
class AnalyticsQuery(BaseModel):
    """Analytics query request."""
    metric: str
    dimensions: Optional[List[str]] = None
    filters: Optional[Dict[str, Any]] = None
    time_period: TimePeriod = TimePeriod.MONTHLY
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    aggregation: Optional[str] = None  # sum, avg, count, etc.
    sort_by: Optional[str] = None
    sort_order: str = "asc"
    limit: Optional[int] = Field(None, ge=1, le=1000)


class AnalyticsResponse(BaseModel):
    """Analytics query response."""
    query_id: str
    data: List[Dict[str, Any]]
    total_rows: int
    execution_time_ms: int
    cached: bool = False
    metadata: Optional[Dict[str, Any]] = None


# KPI and Alert Schemas
class KPIDefinition(BaseModel):
    """KPI definition."""
    id: uuid.UUID
    name: str
    description: str
    metric_type: MetricType
    target_value: Decimal
    current_value: Decimal
    unit: str
    trend: str  # up, down, stable
    status: str  # good, warning, critical
    calculation_formula: str
    update_frequency: str


class KPIAlert(BaseModel):
    """KPI alert configuration."""
    id: uuid.UUID
    kpi_id: uuid.UUID
    alert_type: str  # threshold, trend, anomaly
    threshold_value: Optional[Decimal] = None
    trend_direction: Optional[str] = None
    notification_channels: List[str]
    is_active: bool = True
    last_triggered: Optional[datetime] = None


# Export and Integration Schemas
class ExportRequest(BaseModel):
    """Data export request."""
    data_type: str
    format: ReportFormat
    filters: Optional[Dict[str, Any]] = None
    fields: Optional[List[str]] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    compression: bool = False
    email_recipient: Optional[str] = None


class ExportResponse(BaseModel):
    """Data export response."""
    export_id: uuid.UUID
    status: ReportStatus
    file_path: Optional[str]
    download_url: Optional[str]
    file_size: Optional[int]
    expires_at: Optional[datetime]
    created_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]


# Scheduled Report Schemas
class ScheduledReport(BaseModel):
    """Scheduled report configuration."""
    id: uuid.UUID
    report_request: ReportRequest
    schedule_expression: str  # cron expression
    next_run: datetime
    last_run: Optional[datetime] = None
    is_active: bool = True
    created_by: uuid.UUID
    created_at: datetime


# Comparison and Benchmark Schemas
class ComparisonRequest(BaseModel):
    """Data comparison request."""
    primary_period: Dict[str, date]  # {from, to}
    comparison_period: Dict[str, date]  # {from, to}
    metrics: List[str]
    dimensions: Optional[List[str]] = None
    filters: Optional[Dict[str, Any]] = None


class ComparisonResponse(BaseModel):
    """Data comparison response."""
    primary_data: Dict[str, Any]
    comparison_data: Dict[str, Any]
    variance_analysis: Dict[str, Dict[str, Any]]  # metric -> {absolute_change, percentage_change, significance}
    insights: List[str]


# Forecasting Schemas
class ForecastRequest(BaseModel):
    """Forecasting request."""
    metric: str
    forecast_period: int  # number of periods to forecast
    historical_periods: int  # number of periods to use for training
    confidence_level: Decimal = Field(Decimal('0.95'), ge=Decimal('0.8'), le=Decimal('0.99'))
    seasonality: bool = True
    filters: Optional[Dict[str, Any]] = None


class ForecastResponse(BaseModel):
    """Forecasting response."""
    metric: str
    forecast_data: List[Dict[str, Any]]  # period -> {value, confidence_interval_lower, confidence_interval_upper}
    accuracy_metrics: Dict[str, Decimal]  # mae, rmse, mape
    model_info: Dict[str, Any]
    generated_at: datetime


# Data Quality Schemas
class DataQualityReport(BaseModel):
    """Data quality assessment."""
    table_name: str
    total_records: int
    duplicate_records: int
    null_values: Dict[str, int]  # column -> count
    invalid_values: Dict[str, int]  # column -> count
    completeness_score: Decimal  # percentage
    accuracy_score: Decimal  # percentage
    last_updated: datetime


class DataValidationRule(BaseModel):
    """Data validation rule."""
    id: uuid.UUID
    table_name: str
    column_name: str
    rule_type: str  # not_null, unique, range, pattern
    rule_definition: str
    is_active: bool = True
    violation_count: int = 0
    last_checked: Optional[datetime] = None


# Search and Filter Schemas
class ReportSearchRequest(BaseModel):
    """Report search request."""
    query: Optional[str] = Field(None, max_length=200)
    report_type: Optional[ReportType] = None
    status: Optional[ReportStatus] = None
    created_by: Optional[uuid.UUID] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


# Template Schemas
class ReportTemplate(BaseModel):
    """Report template."""
    id: uuid.UUID
    name: str
    description: str
    report_type: ReportType
    template_definition: Dict[str, Any]
    default_parameters: Dict[str, Any]
    is_public: bool = False
    created_by: uuid.UUID
    created_at: datetime
    usage_count: int = 0


class ReportTemplateCreate(BaseModel):
    """Schema for creating report templates."""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(..., min_length=1, max_length=500)
    report_type: ReportType
    template_definition: Dict[str, Any]
    default_parameters: Dict[str, Any] = Field(default_factory=dict)
    is_public: bool = False


# Visualization Schemas
class ChartConfig(BaseModel):
    """Chart configuration."""
    chart_type: str  # line, bar, pie, scatter, etc.
    title: str
    x_axis: str
    y_axis: str
    series: Optional[List[str]] = None
    colors: Optional[List[str]] = None
    filters: Optional[Dict[str, Any]] = None


class VisualizationResponse(BaseModel):
    """Visualization data response."""
    chart_config: ChartConfig
    data: List[Dict[str, Any]]
    metadata: Optional[Dict[str, Any]] = None
    generated_at: datetime
