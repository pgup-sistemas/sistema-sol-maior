"""Service helpers for academic calendar queries."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable, List, Sequence

from sqlalchemy import and_, or_, select

from solmaior_backend.db.models.core import AcademicCalendar

from .base import TenantService


@dataclass(frozen=True)
class CalendarBlock:
    start_date: date
    end_date: date
    type: str
    blocks_scheduling: bool
    is_recurring: bool
    recurrence_pattern: str | None


class AcademicCalendarService(TenantService):
    """Provides calendar lookups for scheduling operations."""

    def list_blocks(
        self,
        *,
        start: date,
        end: date,
        include_non_blocking: bool = False,
    ) -> list[CalendarBlock]:
        if end < start:
            raise ValueError("Periodo inválido: end < start")

        school_id = self._current_school_id()

        stmt = select(AcademicCalendar).where(
            AcademicCalendar.school_id == school_id,
            or_(
                and_(AcademicCalendar.start_date <= end, AcademicCalendar.end_date >= start),
                AcademicCalendar.is_recurring.is_(True),
            ),
        )

        rows = list(self.session.scalars(stmt))
        blocks: list[CalendarBlock] = []
        for item in rows:
            occurrences = self._expand_occurrences(item, start, end)
            for occurrence in occurrences:
                if occurrence.blocks_scheduling or include_non_blocking:
                    blocks.append(occurrence)
        return blocks

    def has_blocking_period(self, *, start: date, end: date) -> bool:
        blocks = self.list_blocks(start=start, end=end, include_non_blocking=False)
        return any(block.blocks_scheduling for block in blocks)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _expand_occurrences(
        self,
        event: AcademicCalendar,
        start: date,
        end: date,
    ) -> list[CalendarBlock]:
        if not event.is_recurring:
            return [
                CalendarBlock(
                    start_date=max(event.start_date, start),
                    end_date=min(event.end_date, end),
                    type=event.type,
                    blocks_scheduling=event.blocks_scheduling,
                    is_recurring=False,
                    recurrence_pattern=None,
                )
            ]

        pattern = event.recurrence_pattern
        if pattern not in {"yearly", "monthly", "weekly"}:
            return []

        occurrences: list[CalendarBlock] = []
        current_start, current_end = self._align_recurring_window(event, start)
        while current_start <= end:
            overlap_start = max(current_start, start)
            overlap_end = min(current_end, end)
            if overlap_start <= overlap_end:
                occurrences.append(
                    CalendarBlock(
                        start_date=overlap_start,
                        end_date=overlap_end,
                        type=event.type,
                        blocks_scheduling=event.blocks_scheduling,
                        is_recurring=True,
                        recurrence_pattern=pattern,
                    )
                )
            current_start, current_end = self._next_occurrence(current_start, current_end, pattern)
        return occurrences

    def _align_recurring_window(self, event: AcademicCalendar, period_start: date) -> tuple[date, date]:
        start_date = event.start_date
        end_date = event.end_date
        delta = end_date - start_date

        if event.recurrence_pattern == "weekly":
            weeks = max(0, (period_start - start_date).days // 7)
            start_date = start_date + timedelta(weeks=weeks)
            end_date = start_date + delta
        elif event.recurrence_pattern == "monthly":
            year = period_start.year
            month = period_start.month
            start_date = start_date.replace(year=year, month=month)
            end_date = start_date + delta
        elif event.recurrence_pattern == "yearly":
            start_date = start_date.replace(year=period_start.year)
            end_date = start_date + delta

        return start_date, end_date

    def _next_occurrence(self, start: date, end: date, pattern: str) -> tuple[date, date]:
        delta = end - start
        if pattern == "weekly":
            start += timedelta(weeks=1)
            end = start + delta
        elif pattern == "monthly":
            year = start.year + (start.month // 12)
            month = (start.month % 12) + 1
            day = min(start.day, self._days_in_month(year, month))
            start = start.replace(year=year, month=month, day=day)
            end = start + delta
        elif pattern == "yearly":
            start = start.replace(year=start.year + 1)
            end = start + delta
        return start, end

    @staticmethod
    def _days_in_month(year: int, month: int) -> int:
        if month == 12:
            next_month = date(year + 1, 1, 1)
        else:
            next_month = date(year, month + 1, 1)
        return (next_month - timedelta(days=1)).day
