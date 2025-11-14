"""Pedagogical module schemas following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from typing import Optional, List
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, validator


# Lesson Schemas
class LessonBase(BaseModel):
    """Base lesson schema."""
    title: str = Field(..., min_length=2, max_length=200, description="Lesson title")
    description: Optional[str] = Field(None, max_length=1000, description="Lesson description")
    teacher_id: uuid.UUID = Field(..., description="Teacher ID")
    student_id: uuid.UUID = Field(..., description="Student ID")
    course_id: Optional[uuid.UUID] = Field(None, description="Course ID")
    room_id: Optional[uuid.UUID] = Field(None, description="Room ID")
    scheduled_date: date = Field(..., description="Scheduled date")
    start_time: time = Field(..., description="Start time")
    end_time: time = Field(..., description="End time")
    lesson_type: str = Field(default="regular", description="Lesson type")
    status: str = Field(default="scheduled", description="Lesson status")
    notes: Optional[str] = Field(None, max_length=2000, description="Lesson notes")
    recurring_pattern: Optional[str] = Field(None, description="Recurring pattern")
    max_students: int = Field(default=1, ge=1, description="Maximum students")
    is_online: bool = Field(default=False, description="Online lesson")
    meeting_url: Optional[str] = Field(None, max_length=500, description="Meeting URL")
    recording_url: Optional[str] = Field(None, max_length=500, description="Recording URL")

    @validator('lesson_type')
    def validate_lesson_type(cls, v):
        allowed_types = ['regular', 'trial', 'makeup', 'group', 'workshop', 'recital', 'exam']
        if v not in allowed_types:
            raise ValueError(f'Lesson type must be one of: {allowed_types}')
        return v

    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ['scheduled', 'confirmed', 'in_progress', 'completed', 'cancelled', 'no_show']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    @validator('end_time')
    def validate_time_order(cls, v, values):
        if 'start_time' in values and v <= values['start_time']:
            raise ValueError('End time must be after start time')
        return v

    model_config = ConfigDict(extra="forbid")


class LessonCreate(LessonBase):
    """Lesson creation schema."""
    pass


class LessonUpdate(BaseModel):
    """Lesson update schema."""
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    teacher_id: Optional[uuid.UUID] = None
    student_id: Optional[uuid.UUID] = None
    course_id: Optional[uuid.UUID] = None
    room_id: Optional[uuid.UUID] = None
    scheduled_date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    lesson_type: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=2000)
    recurring_pattern: Optional[str] = None
    max_students: Optional[int] = Field(None, ge=1)
    is_online: Optional[bool] = None
    meeting_url: Optional[str] = Field(None, max_length=500)
    recording_url: Optional[str] = Field(None, max_length=500)

    @validator('lesson_type')
    def validate_lesson_type(cls, v):
        if v is not None:
            allowed_types = ['regular', 'trial', 'makeup', 'group', 'workshop', 'recital', 'exam']
            if v not in allowed_types:
                raise ValueError(f'Lesson type must be one of: {allowed_types}')
        return v

    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['scheduled', 'confirmed', 'in_progress', 'completed', 'cancelled', 'no_show']
            if v not in allowed_statuses:
                raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class LessonResponse(LessonBase):
    """Lesson response schema."""
    id: uuid.UUID = Field(..., description="Lesson ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    actual_start_time: Optional[datetime] = Field(None, description="Actual start time")
    actual_end_time: Optional[datetime] = Field(None, description="Actual end time")
    cancellation_reason: Optional[str] = Field(None, description="Cancellation reason")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class LessonWithDetails(LessonResponse):
    """Lesson response with related entities."""
    teacher: dict = Field(..., description="Teacher information")
    student: dict = Field(..., description="Student information")
    course: Optional[dict] = Field(None, description="Course information")
    room: Optional[dict] = Field(None, description="Room information")
    attendance: Optional[dict] = Field(None, description="Attendance record")
    homework: List[dict] = Field(default=[], description="Homework assignments")
    feedback: Optional[dict] = Field(None, description="Lesson feedback")

    model_config = ConfigDict(from_attributes=True)


class LessonListResponse(BaseModel):
    """Lesson list response schema."""
    items: List[LessonResponse] = Field(..., description="Lesson list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Attendance Schemas
class AttendanceBase(BaseModel):
    """Base attendance schema."""
    lesson_id: uuid.UUID = Field(..., description="Lesson ID")
    student_id: uuid.UUID = Field(..., description="Student ID")
    status: str = Field(..., description="Attendance status")
    check_in_time: Optional[datetime] = Field(None, description="Check-in time")
    check_out_time: Optional[datetime] = Field(None, description="Check-out time")
    notes: Optional[str] = Field(None, max_length=500, description="Attendance notes")
    late_minutes: int = Field(default=0, ge=0, description="Minutes late")
    excused: bool = Field(default=False, description="Excused absence")
    excuse_reason: Optional[str] = Field(None, max_length=500, description="Excuse reason")

    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ['present', 'absent', 'late', 'excused', 'no_show']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class AttendanceCreate(AttendanceBase):
    """Attendance creation schema."""
    pass


class AttendanceUpdate(BaseModel):
    """Attendance update schema."""
    status: Optional[str] = None
    check_in_time: Optional[datetime] = None
    check_out_time: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=500)
    late_minutes: Optional[int] = Field(None, ge=0)
    excused: Optional[bool] = None
    excuse_reason: Optional[str] = Field(None, max_length=500)

    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['present', 'absent', 'late', 'excused', 'no_show']
            if v not in allowed_statuses:
                raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class AttendanceResponse(AttendanceBase):
    """Attendance response schema."""
    id: uuid.UUID = Field(..., description="Attendance ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    marked_by: Optional[uuid.UUID] = Field(None, description="Who marked attendance")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class AttendanceListResponse(BaseModel):
    """Attendance list response schema."""
    items: List[AttendanceResponse] = Field(..., description="Attendance list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Homework Schemas
class HomeworkBase(BaseModel):
    """Base homework schema."""
    lesson_id: uuid.UUID = Field(..., description="Lesson ID")
    student_id: uuid.UUID = Field(..., description="Student ID")
    title: str = Field(..., min_length=2, max_length=200, description="Homework title")
    description: str = Field(..., max_length=2000, description="Homework description")
    due_date: date = Field(..., description="Due date")
    status: str = Field(default="assigned", description="Homework status")
    priority: str = Field(default="normal", description="Priority level")
    estimated_duration: int = Field(default=30, ge=1, description="Estimated duration in minutes")
    submission_notes: Optional[str] = Field(None, max_length=1000, description="Submission notes")
    submitted_at: Optional[datetime] = Field(None, description="Submission timestamp")
    graded_at: Optional[datetime] = Field(None, description="Grading timestamp")
    grade: Optional[Decimal] = Field(None, ge=0, le=10, description="Grade (0-10)")
    max_grade: Decimal = Field(default=Decimal("10.00"), ge=1, description="Maximum grade")
    feedback: Optional[str] = Field(None, max_length=1000, description="Teacher feedback")

    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ['assigned', 'in_progress', 'submitted', 'graded', 'returned', 'overdue']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    @validator('priority')
    def validate_priority(cls, v):
        allowed_priorities = ['low', 'normal', 'high', 'urgent']
        if v not in allowed_priorities:
            raise ValueError(f'Priority must be one of: {allowed_priorities}')
        return v

    @validator('grade')
    def validate_grade(cls, v, values):
        if v is not None and 'max_grade' in values:
            if v > values['max_grade']:
                raise ValueError('Grade cannot exceed maximum grade')
        return v

    model_config = ConfigDict(extra="forbid")


class HomeworkCreate(HomeworkBase):
    """Homework creation schema."""
    pass


class HomeworkUpdate(BaseModel):
    """Homework update schema."""
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    due_date: Optional[date] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    estimated_duration: Optional[int] = Field(None, ge=1)
    submission_notes: Optional[str] = Field(None, max_length=1000)
    submitted_at: Optional[datetime] = None
    graded_at: Optional[datetime] = None
    grade: Optional[Decimal] = Field(None, ge=0, le=10)
    max_grade: Optional[Decimal] = Field(None, ge=1)
    feedback: Optional[str] = Field(None, max_length=1000)

    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['assigned', 'in_progress', 'submitted', 'graded', 'returned', 'overdue']
            if v not in allowed_statuses:
                raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    @validator('priority')
    def validate_priority(cls, v):
        if v is not None:
            allowed_priorities = ['low', 'normal', 'high', 'urgent']
            if v not in allowed_priorities:
                raise ValueError(f'Priority must be one of: {allowed_priorities}')
        return v

    model_config = ConfigDict(extra="forbid")


class HomeworkResponse(HomeworkBase):
    """Homework response schema."""
    id: uuid.UUID = Field(..., description="Homework ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    assigned_by: uuid.UUID = Field(..., description="Teacher who assigned")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class HomeworkWithDetails(HomeworkResponse):
    """Homework response with related entities."""
    lesson: dict = Field(..., description="Lesson information")
    student: dict = Field(..., description="Student information")
    teacher: dict = Field(..., description="Teacher information")

    model_config = ConfigDict(from_attributes=True)


class HomeworkListResponse(BaseModel):
    """Homework list response schema."""
    items: List[HomeworkResponse] = Field(..., description="Homework list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Feedback Schemas
class FeedbackBase(BaseModel):
    """Base feedback schema."""
    lesson_id: uuid.UUID = Field(..., description="Lesson ID")
    student_id: uuid.UUID = Field(..., description="Student ID")
    teacher_id: uuid.UUID = Field(..., description="Teacher ID")
    rating: int = Field(..., ge=1, le=5, description="Rating (1-5)")
    performance_rating: int = Field(..., ge=1, le=5, description="Performance rating (1-5)")
    progress_rating: int = Field(..., ge=1, le=5, description="Progress rating (1-5)")
    behavior_rating: int = Field(..., ge=1, le=5, description="Behavior rating (1-5)")
    comments: str = Field(..., max_length=2000, description="Teacher comments")
    strengths: Optional[str] = Field(None, max_length=1000, description="Student strengths")
    improvements: Optional[str] = Field(None, max_length=1000, description="Areas for improvement")
    next_steps: Optional[str] = Field(None, max_length=1000, description="Next steps")
    practice_suggestions: Optional[str] = Field(None, max_length=1000, description="Practice suggestions")
    parent_notes: Optional[str] = Field(None, max_length=1000, description="Notes for parents")
    is_private: bool = Field(default=False, description="Private feedback")

    model_config = ConfigDict(extra="forbid")


class FeedbackCreate(FeedbackBase):
    """Feedback creation schema."""
    pass


class FeedbackUpdate(BaseModel):
    """Feedback update schema."""
    rating: Optional[int] = Field(None, ge=1, le=5)
    performance_rating: Optional[int] = Field(None, ge=1, le=5)
    progress_rating: Optional[int] = Field(None, ge=1, le=5)
    behavior_rating: Optional[int] = Field(None, ge=1, le=5)
    comments: Optional[str] = Field(None, max_length=2000)
    strengths: Optional[str] = Field(None, max_length=1000)
    improvements: Optional[str] = Field(None, max_length=1000)
    next_steps: Optional[str] = Field(None, max_length=1000)
    practice_suggestions: Optional[str] = Field(None, max_length=1000)
    parent_notes: Optional[str] = Field(None, max_length=1000)
    is_private: Optional[bool] = None

    model_config = ConfigDict(extra="forbid")


class FeedbackResponse(FeedbackBase):
    """Feedback response schema."""
    id: uuid.UUID = Field(..., description="Feedback ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class FeedbackWithDetails(FeedbackResponse):
    """Feedback response with related entities."""
    lesson: dict = Field(..., description="Lesson information")
    student: dict = Field(..., description="Student information")
    teacher: dict = Field(..., description="Teacher information")

    model_config = ConfigDict(from_attributes=True)


class FeedbackListResponse(BaseModel):
    """Feedback list response schema."""
    items: List[FeedbackResponse] = Field(..., description="Feedback list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Search and Filter Schemas
class LessonSearchRequest(BaseModel):
    """Lesson search request schema."""
    query: Optional[str] = Field(None, min_length=2, description="Search query")
    teacher_id: Optional[uuid.UUID] = Field(None, description="Filter by teacher")
    student_id: Optional[uuid.UUID] = Field(None, description="Filter by student")
    course_id: Optional[uuid.UUID] = Field(None, description="Filter by course")
    status: Optional[str] = Field(None, description="Filter by status")
    lesson_type: Optional[str] = Field(None, description="Filter by lesson type")
    date_from: Optional[date] = Field(None, description="Start date filter")
    date_to: Optional[date] = Field(None, description="End date filter")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Page size")

    model_config = ConfigDict(extra="forbid")


class AttendanceSearchRequest(BaseModel):
    """Attendance search request schema."""
    student_id: Optional[uuid.UUID] = Field(None, description="Filter by student")
    lesson_id: Optional[uuid.UUID] = Field(None, description="Filter by lesson")
    status: Optional[str] = Field(None, description="Filter by status")
    date_from: Optional[date] = Field(None, description="Start date filter")
    date_to: Optional[date] = Field(None, description="End date filter")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Page size")

    model_config = ConfigDict(extra="forbid")


class HomeworkSearchRequest(BaseModel):
    """Homework search request schema."""
    student_id: Optional[uuid.UUID] = Field(None, description="Filter by student")
    lesson_id: Optional[uuid.UUID] = Field(None, description="Filter by lesson")
    status: Optional[str] = Field(None, description="Filter by status")
    priority: Optional[str] = Field(None, description="Filter by priority")
    date_from: Optional[date] = Field(None, description="Start date filter")
    date_to: Optional[date] = Field(None, description="End date filter")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Page size")

    model_config = ConfigDict(extra="forbid")


class FeedbackSearchRequest(BaseModel):
    """Feedback search request schema."""
    student_id: Optional[uuid.UUID] = Field(None, description="Filter by student")
    teacher_id: Optional[uuid.UUID] = Field(None, description="Filter by teacher")
    lesson_id: Optional[uuid.UUID] = Field(None, description="Filter by lesson")
    rating_min: Optional[int] = Field(None, ge=1, le=5, description="Minimum rating")
    rating_max: Optional[int] = Field(None, ge=1, le=5, description="Maximum rating")
    date_from: Optional[date] = Field(None, description="Start date filter")
    date_to: Optional[date] = Field(None, description="End date filter")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Page size")

    model_config = ConfigDict(extra="forbid")


# Bulk Operations Schemas
class BulkAttendanceCreate(BaseModel):
    """Bulk attendance creation schema."""
    lesson_id: uuid.UUID = Field(..., description="Lesson ID")
    attendance_records: List[dict] = Field(..., description="List of attendance records")

    model_config = ConfigDict(extra="forbid")


class BulkHomeworkCreate(BaseModel):
    """Bulk homework creation schema."""
    lesson_id: uuid.UUID = Field(..., description="Lesson ID")
    student_ids: List[uuid.UUID] = Field(..., description="List of student IDs")
    homework_data: HomeworkCreate = Field(..., description="Homework template")

    model_config = ConfigDict(extra="forbid")


# Statistics Schemas
class LessonStats(BaseModel):
    """Lesson statistics schema."""
    total_lessons: int = Field(..., description="Total lessons")
    completed_lessons: int = Field(..., description="Completed lessons")
    cancelled_lessons: int = Field(..., description="Cancelled lessons")
    upcoming_lessons: int = Field(..., description="Upcoming lessons")
    average_duration: Decimal = Field(..., description="Average lesson duration")
    attendance_rate: Decimal = Field(..., description="Attendance rate")

    model_config = ConfigDict(from_attributes=True)


class StudentProgressStats(BaseModel):
    """Student progress statistics schema."""
    total_lessons: int = Field(..., description="Total lessons attended")
    attendance_rate: Decimal = Field(..., description="Attendance rate")
    homework_completion_rate: Decimal = Field(..., description="Homework completion rate")
    average_grade: Decimal = Field(..., description="Average homework grade")
    average_feedback_rating: Decimal = Field(..., description="Average feedback rating")
    last_lesson_date: Optional[date] = Field(None, description="Last lesson date")
    next_lesson_date: Optional[date] = Field(None, description="Next lesson date")

    model_config = ConfigDict(from_attributes=True)
