"""Pydantic schemas for lesson scheduling APIs."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Literal, Optional, List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

LESSON_STATUS = Literal["scheduled", "confirmed", "completed", "cancelled", "rescheduled"]
FULLCALENDAR_EVENT_COLORS = {
    "scheduled": "#2563eb",
    "confirmed": "#16a34a",
    "completed": "#0f172a",
    "cancelled": "#dc2626",
    "rescheduled": "#f97316",
}


class LessonBase(BaseModel):
    course_id: UUID
    teacher_id: UUID
    room_id: UUID
    date: date
    start_time: time
    end_time: time
    duration: int = Field(..., description="Duration in minutes")
    is_group: bool = False
    max_students: int = 1
    status: LESSON_STATUS = "scheduled"
    notes: Optional[str] = None
    makeup_lesson: bool = False
    original_lesson_id: Optional[UUID] = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def ensure_duration_matches_times(self) -> "LessonBase":
        start = self.start_time
        end = self.end_time
        duration = self.duration
        if end <= start:
            raise ValueError("end_time deve ser maior que start_time")
        expected_end = (datetime.combine(date.today(), start) + timedelta(minutes=duration)).time()
        if expected_end != end:
            raise ValueError("end_time não corresponde à duration")
        return self


class LessonCreate(LessonBase):
    pass


class LessonUpdate(BaseModel):
    course_id: Optional[UUID] = None
    teacher_id: Optional[UUID] = None
    room_id: Optional[UUID] = None
    date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    duration: Optional[int] = None
    is_group: Optional[bool] = None
    max_students: Optional[int] = None
    status: Optional[LESSON_STATUS] = None
    notes: Optional[str] = None
    makeup_lesson: Optional[bool] = None
    original_lesson_id: Optional[UUID] = None

    model_config = ConfigDict(extra="forbid")


class LessonResponse(LessonBase):
    id: UUID
    school_id: UUID
    created_at: datetime
    updated_at: datetime
    confirmed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    cancelled_by_id: Optional[UUID] = None
    cancellation_reason: Optional[str] = None
    completed_at: Optional[datetime] = None
    rescheduled_at: Optional[datetime] = None
    status_changed_by_id: Optional[UUID] = None

    model_config = ConfigDict(from_attributes=True)


class LessonListResponse(BaseModel):
    items: list[LessonResponse]
    total: int
    page: int
    page_size: int

    model_config = ConfigDict(from_attributes=True)


class LessonStatusUpdate(BaseModel):
    status: LESSON_STATUS
    reason: Optional[str] = None
    changed_by: Optional[UUID] = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def ensure_reason_for_cancel(self) -> "LessonStatusUpdate":
        if self.status == "cancelled" and not self.reason:
            raise ValueError("reason é obrigatório ao cancelar a aula")
        return self


class LessonStudentResponse(BaseModel):
    id: UUID
    lesson_id: UUID
    student_id: UUID
    enrollment_status: Literal["enrolled", "waitlist", "dropped"]
    enrolled_at: datetime
    dropped_at: Optional[datetime] = None
    student_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class LessonStudentCreate(BaseModel):
    student_id: UUID
    enrollment_status: Optional[Literal["enrolled", "waitlist", "dropped"]] = None

    model_config = ConfigDict(extra="forbid")


class LessonStudentListResponse(BaseModel):
    items: list[LessonStudentResponse]

    model_config = ConfigDict(from_attributes=True)


ATTENDANCE_STATUS = Literal["present", "absent", "justified", "late"]


class AttendanceBase(BaseModel):
    student_id: UUID
    status: ATTENDANCE_STATUS = "present"
    arrival_time: Optional[time] = None
    justification: Optional[str] = None
    notes: Optional[str] = None
    marked_by: Optional[UUID] = None

    model_config = ConfigDict(extra="forbid")


class AttendanceCreate(AttendanceBase):
    marked_by: UUID


class AttendanceUpdate(BaseModel):
    status: Optional[ATTENDANCE_STATUS] = None
    arrival_time: Optional[time] = None
    justification: Optional[str] = None
    notes: Optional[str] = None
    marked_by: Optional[UUID] = None

    model_config = ConfigDict(extra="forbid")


class AttendanceResponse(BaseModel):
    id: UUID
    lesson_id: UUID
    student_id: UUID
    status: ATTENDANCE_STATUS
    arrival_time: Optional[time] = None
    justification: Optional[str] = None
    notes: Optional[str] = None
    marked_by_id: UUID
    marked_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AttendanceListResponse(BaseModel):
    items: list[AttendanceResponse]

    model_config = ConfigDict(from_attributes=True)


class AttendanceReportGroup(BaseModel):
    teacher_id: Optional[UUID] = None
    course_id: Optional[UUID] = None
    student_id: Optional[UUID] = None
    status: Optional[ATTENDANCE_STATUS] = None
    lesson_date: Optional[date] = None


class AttendanceReportTotals(BaseModel):
    total: int
    present: int
    absent: int
    justified: int
    late: int


class AttendanceReportItem(BaseModel):
    group: AttendanceReportGroup
    totals: AttendanceReportTotals


class AttendanceReportResponse(BaseModel):
    items: list[AttendanceReportItem]


class LessonMediaCreate(BaseModel):
    title: str = Field(..., max_length=255)
    media_type: Literal["video", "audio", "document", "image"]
    uploaded_by: UUID
    description: Optional[str] = None
    file_upload_id: Optional[UUID] = None
    file_url: Optional[str] = None
    external_url: Optional[str] = None
    duration_seconds: Optional[int] = None
    thumbnail_url: Optional[str] = None
    visible_to_students: Optional[bool] = True
    download_allowed: Optional[bool] = False

    model_config = ConfigDict(extra="forbid")


class LessonMediaResponse(BaseModel):
    id: UUID
    lesson_id: UUID
    title: str
    description: Optional[str] = None
    media_type: Literal["video", "audio", "document", "image"]
    file_url: Optional[str] = None
    external_url: Optional[str] = None
    duration_seconds: Optional[int] = None
    thumbnail_url: Optional[str] = None
    uploaded_by_id: UUID
    visible_to_students: bool
    download_allowed: bool
    views_count: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LessonMediaListResponse(BaseModel):
    items: list[LessonMediaResponse]

    model_config = ConfigDict(from_attributes=True)


class LessonBulkCreateRequest(BaseModel):
    course_id: UUID
    teacher_id: UUID
    room_id: UUID
    start_date: date
    end_date: date
    weekdays: List[int] = Field(..., min_length=1, description="List of weekdays (0=Monday)")
    start_time: time
    duration: int = Field(..., ge=1)
    is_group: bool = False
    max_students: int = 1
    notes: Optional[str] = None
    skip_dates: Optional[List[date]] = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_dates_and_weekdays(self) -> "LessonBulkCreateRequest":
        if self.end_date < self.start_date:
            raise ValueError("end_date deve ser igual ou posterior a start_date")
        for weekday in self.weekdays:
            if weekday < 0 or weekday > 6:
                raise ValueError("weekdays deve conter valores entre 0 e 6")
        if self.skip_dates:
            for skip_date in self.skip_dates:
                if skip_date < self.start_date or skip_date > self.end_date:
                    raise ValueError("skip_dates deve estar entre start_date e end_date")
        return self


class LessonBulkCreateResult(BaseModel):
    created_ids: list[UUID]
    skipped: list[dict]
    total_created: int
    total_skipped: int

    model_config = ConfigDict(from_attributes=True)


class CalendarEvent(BaseModel):
    id: UUID
    title: str
    start: datetime
    end: datetime
    extendedProps: dict
    backgroundColor: str
    borderColor: str
    allDay: bool = False

    model_config = ConfigDict(from_attributes=True)


class CalendarResponse(BaseModel):
    items: list[CalendarEvent]

    model_config = ConfigDict(from_attributes=True)
