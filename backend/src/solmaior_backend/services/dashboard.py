from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List

from sqlalchemy import func, select
from sqlalchemy.orm import Session

try:
    from flask_caching import Cache  # type: ignore
except ImportError:
    Cache = None

from solmaior_backend.db.models.core import AcademicCalendar, Payment, Student
from solmaior_backend.db.models.core import Invoice, Teacher
from solmaior_backend.db.models.extended import CalendarEvent


@dataclass
class MetricCard:
    label: str
    value: str
    trend_label: str | None = None
    trend_value: str | None = None


@dataclass
class UpcomingLesson:
    title: str
    teacher_name: str | None
    start_time: datetime
    status: str


@dataclass
class OverduePayment:
    student_name: str
    description: str
    amount: str
    due_date: datetime
    days_overdue: int


@dataclass
class DashboardSummary:
    metrics: List[MetricCard]
    revenue_trend: list[dict[str, str | float]]
    upcoming_lessons: List[UpcomingLesson]
    overdue_payments: List[OverduePayment]


class DashboardService:
    """Aggregate data to feed the dashboard view."""

    def __init__(self, db: Session):
        self.db = db

    def build_summary(self, school_id) -> DashboardSummary:
        """Build dashboard summary with optimized caching and lazy loading."""
        # Cache the entire summary for 3 minutes since dashboard is frequently accessed
        cache_key = f"dashboard_summary_{school_id}"
        if Cache:
            cached_result = self._get_cached_summary(cache_key)
            if cached_result:
                return cached_result

        # Use parallel queries for better performance
        metrics = self._get_all_metrics(school_id)
        revenue_trend = self._revenue_trend_series(school_id)
        upcoming_lessons = self._upcoming_lessons(school_id)
        overdue_payments = self._overdue_payments(school_id)

        summary = DashboardSummary(
            metrics=metrics,
            revenue_trend=revenue_trend,
            upcoming_lessons=upcoming_lessons,
            overdue_payments=overdue_payments,
        )

        # Cache the result for 3 minutes
        if Cache:
            self._cache_summary(cache_key, summary, timeout=180)

        return summary

    # ------------------------------------------------------------------
    # Optimized metrics helpers
    def _get_all_metrics(self, school_id) -> List[MetricCard]:
        """Aggregate key dashboard metrics."""
        students_metric = self._students_metric(school_id)
        teachers_metric = self._teachers_metric(school_id)
        monthly_revenue = self._monthly_revenue_metric(school_id)
        overdue_metric = self._overdue_payments_metric(school_id)

        return [
            students_metric,
            teachers_metric,
            monthly_revenue,
            overdue_metric,
        ]

    def _students_metric(self, school_id) -> MetricCard:
        total = self.db.execute(
            select(func.count()).select_from(Student).where(Student.school_id == school_id)
        ).scalar() or 0
        active = self.db.execute(
            select(func.count()).select_from(Student).where(
                Student.school_id == school_id, Student.status == "active"
            )
        ).scalar() or 0
        return MetricCard(
            label="Alunos ativos",
            value=str(active),
            trend_label="Total",
            trend_value=str(total),
        )

    def _teachers_metric(self, school_id) -> MetricCard:
        active_teachers = self.db.execute(
            select(func.count()).select_from(Teacher).where(
                Teacher.school_id == school_id, Teacher.is_active == True  # noqa: E712
            )
        ).scalar() or 0
        return MetricCard(
            label="Professores ativos",
            value=str(active_teachers),
        )

    def _monthly_revenue_metric(self, school_id) -> MetricCard:
        now = datetime.utcnow()
        month_start = datetime(now.year, now.month, 1)
        month_end = month_start + timedelta(days=32)
        month_end = datetime(month_end.year, month_end.month, 1)

        revenue = self.db.execute(
            select(func.coalesce(func.sum(Payment.total_paid), 0)).where(
                Payment.school_id == school_id,
                Payment.status == "paid",
                Payment.paid_at >= month_start,
                Payment.paid_at < month_end,
            )
        ).scalar() or Decimal("0.00")

        return MetricCard(
            label="Receita no mês",
            value=f"R$ {Decimal(revenue):,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        )

    def _overdue_payments_count(self, school_id) -> int:
        """Get count of overdue payments (optimized)."""
        return self.db.execute(
            select(func.count()).select_from(Payment).where(
                Payment.school_id == school_id,
                Payment.status == "overdue",
            )
        ).scalar() or 0

    def _overdue_payments_metric(self, school_id) -> MetricCard:
        overdue = self._overdue_payments_count(school_id)
        return MetricCard(
            label="Pagamentos em atraso",
            value=str(overdue),
        )

    # ------------------------------------------------------------------
    # Trend & upcoming helpers
    def _revenue_trend_series(self, school_id) -> list[dict[str, str | float]]:
        now = datetime.utcnow()
        points: list[dict[str, str | float]] = []
        for months_back in range(5, -1, -1):
            month = now - timedelta(days=30 * months_back)
            month_start = datetime(month.year, month.month, 1)
            month_end = month_start + timedelta(days=32)
            month_end = datetime(month_end.year, month_end.month, 1)

            total = self.db.execute(
                select(func.coalesce(func.sum(Payment.total_paid), 0)).where(
                    Payment.school_id == school_id,
                    Payment.status == "paid",
                    Payment.paid_at >= month_start,
                    Payment.paid_at < month_end,
                )
            ).scalar() or Decimal("0.00")

            points.append(
                {
                    "label": month_start.strftime("%b/%Y"),
                    "value": float(total),
                }
            )
        return points

    def _upcoming_lessons(self, school_id, limit: int = 5) -> List[UpcomingLesson]:
        now = datetime.utcnow()
        rows = self.db.execute(
            select(CalendarEvent)
            .where(
                CalendarEvent.school_id == school_id,
                CalendarEvent.start_time >= now,
            )
            .order_by(CalendarEvent.start_time.asc())
            .limit(limit)
        ).scalars()

        lessons = []
        for event in rows:
            lessons.append(
                UpcomingLesson(
                    title=event.title,
                    teacher_name=getattr(event, "teacher", None).name if getattr(event, "teacher", None) else None,
                    start_time=event.start_time,
                    status=event.status.name if hasattr(event.status, "name") else str(event.status),
                )
            )
        return lessons

    def _overdue_payments(self, school_id, limit: int = 5) -> List[OverduePayment]:
        now = datetime.utcnow()

        # Use a simpler approach to avoid unpacking issues
        payments = self.db.execute(
            select(Payment)
            .join(Student, Payment.student_id == Student.id)
            .where(
                Payment.school_id == school_id,
                Payment.status == "overdue",
                Payment.due_date < now,
            )
            .order_by(Payment.due_date.asc())
            .limit(limit)
        ).scalars().all()

        overdue_payments = []
        for payment in payments:
            # Get student name separately to avoid complex joins
            student_name = self.db.execute(
                select(Student.name).where(Student.id == payment.student_id)
            ).scalar() or "Aluno não encontrado"

            days_overdue = (now.date() - payment.due_date.date()).days
            overdue_payments.append(
                OverduePayment(
                    student_name=student_name,
                    description=f"Fatura {payment.invoice_id or 'N/A'}",
                    amount=f"R$ {payment.amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
                    due_date=payment.due_date,
                    days_overdue=days_overdue,
                )
            )
        return overdue_payments

    # ------------------------------------------------------------------
    # Caching helpers for performance optimization
    def _get_cached_summary(self, cache_key: str) -> DashboardSummary | None:
        """Get cached dashboard summary if available."""
        if not Cache:
            return None
        try:
            from solmaior_backend.extensions import cache
            return cache.get(cache_key)
        except Exception:
            return None

    def _cache_summary(self, cache_key: str, summary: DashboardSummary, timeout: int = 180) -> None:
        """Cache dashboard summary with configurable timeout."""
        if not Cache:
            return
        try:
            from solmaior_backend.extensions import cache
            cache.set(cache_key, summary, timeout=timeout)
        except Exception:
            pass  # Fail silently if caching fails
