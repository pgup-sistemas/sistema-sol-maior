"""Pedagogical module service following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, timedelta
from typing import Optional, List, Dict, Any
from decimal import Decimal

from sqlalchemy import select, and_, or_, func, desc, asc
from sqlalchemy.orm import Session, joinedload

from solmaior_backend.db.models.core import Lesson, Attendance, Student, Teacher, Course, Room, LESSON_STATUS_ENUM, ATTENDANCE_STATUS_ENUM
from solmaior_backend.api.schemas.pedagogical import (
    LessonCreate, LessonUpdate, LessonSearchRequest,
    AttendanceCreate, AttendanceUpdate, AttendanceSearchRequest,
    HomeworkCreate, HomeworkUpdate, HomeworkSearchRequest,
    FeedbackCreate, FeedbackUpdate, FeedbackSearchRequest,
    LessonStats, StudentProgressStats
)
from solmaior_backend.middleware.tenant import TenantService


class LessonService:
    """Service for lesson management operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_lesson_by_id(self, lesson_id: uuid.UUID) -> Optional[Lesson]:
        """Get lesson by ID with related data."""
        return self.db.execute(
            select(Lesson)
            .options(
                joinedload(Lesson.teacher),
                joinedload(Lesson.course),
                joinedload(Lesson.room)
            )
            .where(Lesson.id == lesson_id)
        ).scalar_one_or_none()

    def get_lesson_details(self, lesson_id: uuid.UUID, school_id: uuid.UUID) -> Optional[Lesson]:
        """Get lesson details by ID with school validation."""
        lesson = self.get_lesson_by_id(lesson_id)
        if lesson and lesson.school_id == school_id:
            return lesson
        return None

    def get_lessons_by_school(self, school_id: uuid.UUID, filters: Optional[LessonSearchRequest] = None,
                              page: int = 1, page_size: int = 20) -> tuple[List[Lesson], int]:
        """Get lessons by school with optional filters."""
        query = select(Lesson).where(Lesson.school_id == school_id)

        if filters:
            if filters.teacher_id:
                query = query.where(Lesson.teacher_id == filters.teacher_id)
            if filters.student_id:
                query = query.where(Lesson.student_id == filters.student_id)
            if filters.course_id:
                query = query.where(Lesson.course_id == filters.course_id)
            if filters.status:
                query = query.where(Lesson.status == filters.status)
            if filters.lesson_type:
                query = query.where(Lesson.lesson_type == filters.lesson_type)
            if filters.date_from:
                query = query.where(Lesson.date >= filters.date_from)
            if filters.date_to:
                query = query.where(Lesson.date <= filters.date_to)
            if filters.query:
                search_pattern = f"%{filters.query}%"
                query = query.where(
                    or_(
                        Lesson.title.ilike(search_pattern),
                        Lesson.description.ilike(search_pattern)
                    )
                )

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query)

        # Apply pagination and ordering
        query = query.order_by(Lesson.date.asc(), Lesson.start_time.asc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        lessons = self.db.execute(query).scalars().all()

        return list(lessons), total

    def list_lessons(self, school_id: uuid.UUID, page: int = 1, per_page: int = 20,
                     status: Optional[str] = None, student_name: Optional[str] = None,
                     teacher_name: Optional[str] = None, date_from: Optional[date] = None,
                     date_to: Optional[date] = None):
        """List lessons with filters for views."""
        from solmaior_backend.db.models.core import Student, Teacher, Course

        # Always join with related tables to get names
        query = select(Lesson).options(
            joinedload(Lesson.teacher),
            joinedload(Lesson.course)
        ).where(Lesson.school_id == school_id)

        # Join with related tables for name filtering
        if student_name:
            query = query.join(Student, Lesson.student_id == Student.id).where(
                Student.name.ilike(f"%{student_name}%")
            )
        if teacher_name:
            query = query.join(Teacher, Lesson.teacher_id == Teacher.id).where(
                Teacher.name.ilike(f"%{teacher_name}%")
            )

        # Apply filters
        if status:
            query = query.where(Lesson.status == status)
        if date_from:
            query = query.where(Lesson.date >= date_from)
        if date_to:
            query = query.where(Lesson.date <= date_to)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query)

        # Apply pagination and ordering
        query = query.order_by(Lesson.date.asc(), Lesson.start_time.asc())
        query = query.offset((page - 1) * per_page).limit(per_page)

        lessons = self.db.execute(query).scalars().all()

        # Add computed attributes for template
        for lesson in lessons:
            # For lessons with multiple students, show count instead of individual names
            from solmaior_backend.db.models.core import LessonStudent
            student_count = self.db.scalar(
                select(func.count(LessonStudent.id)).where(LessonStudent.lesson_id == lesson.id)
            )
            if student_count == 1:
                # Get the single student name
                student_link = self.db.scalar(
                    select(LessonStudent)
                    .options(joinedload(LessonStudent.student))
                    .where(LessonStudent.lesson_id == lesson.id)
                )
                lesson.student_name = student_link.student.name if student_link and student_link.student else 'N/A'
                lesson.student_email = student_link.student.email if student_link and student_link.student else ''
            else:
                lesson.student_name = f'{student_count} alunos' if student_count > 1 else 'N/A'
                lesson.student_email = ''
            lesson.teacher_name = lesson.teacher.name if lesson.teacher else 'Não atribuído'
            lesson.instrument = lesson.course.instrument if lesson.course else 'N/A'

        # Return pagination object
        class PaginationResult:
            def __init__(self, items, total, page, per_page):
                self.items = items
                self.total = total
                self.page = page
                self.per_page = per_page
                self.pages = (total + per_page - 1) // per_page

        return PaginationResult(list(lessons), total, page, per_page)

    def mark_attendance(self, lesson_id: uuid.UUID, student_id: uuid.UUID, school_id: uuid.UUID) -> bool:
        """Mark attendance for a lesson and student."""
        lesson = self.get_lesson_by_id(lesson_id)
        if not lesson or lesson.school_id != school_id:
            return False

        # Check if attendance already exists
        existing = self.db.execute(
            select(Attendance).where(
                and_(
                    Attendance.lesson_id == lesson_id,
                    Attendance.student_id == student_id
                )
            )
        ).scalar_one_or_none()

        if existing:
            # Update to present if not already
            if existing.status != 'present':
                existing.status = 'present'
                existing.check_in_time = datetime.utcnow()
                self.db.commit()
        else:
            # Create new attendance record
            attendance = Attendance(
                id=uuid.uuid4(),
                school_id=school_id,
                lesson_id=lesson_id,
                student_id=student_id,
                status='present',
                check_in_time=datetime.utcnow(),
                marked_by=None  # Could be current_user.id if available
            )
            self.db.add(attendance)
            self.db.commit()

        return True

    def create_lesson(self, lesson_data: LessonCreate, school_id: uuid.UUID) -> Lesson:
        """Create new lesson."""
        # Validate teacher belongs to same school
        teacher = self.db.get(Teacher, lesson_data.teacher_id)

        if not teacher:
            raise ValueError("Teacher not found")

        if teacher.school_id != school_id:
            raise ValueError("Teacher does not belong to this school")

        # Validate room if provided
        if lesson_data.room_id:
            room = self.db.get(Room, lesson_data.room_id)
            if not room or room.school_id != school_id:
                raise ValueError("Room not found or does not belong to this school")

        # Check for scheduling conflicts
        self._check_scheduling_conflicts(
            lesson_data.teacher_id, lesson_data.scheduled_date,
            lesson_data.start_time, lesson_data.end_time, lesson_data.room_id, school_id
        )

        lesson = Lesson(
            id=uuid.uuid4(),
            school_id=school_id,
            title=lesson_data.title,
            description=lesson_data.description,
            teacher_id=lesson_data.teacher_id,
            course_id=lesson_data.course_id,
            room_id=lesson_data.room_id,
            date=lesson_data.scheduled_date,
            start_time=lesson_data.start_time,
            end_time=lesson_data.end_time,
            lesson_type=lesson_data.lesson_type,
            status=lesson_data.status,
            notes=lesson_data.notes,
            recurring_pattern=lesson_data.recurring_pattern,
            max_students=lesson_data.max_students,
            is_online=lesson_data.is_online,
            meeting_url=lesson_data.meeting_url,
            recording_url=lesson_data.recording_url
        )

        self.db.add(lesson)
        self.db.commit()

        return lesson

    def update_lesson(self, lesson_id: uuid.UUID, update_data: LessonUpdate) -> Optional[Lesson]:
        """Update lesson information."""
        lesson = self.get_lesson_by_id(lesson_id)
        if not lesson:
            return None
        
        # Check for scheduling conflicts if time/date changed
        if (update_data.scheduled_date or update_data.start_time or update_data.end_time or 
            update_data.room_id):
            new_date = update_data.scheduled_date or lesson.scheduled_date
            new_start = update_data.start_time or lesson.start_time
            new_end = update_data.end_time or lesson.end_time
            new_room = update_data.room_id or lesson.room_id
            new_teacher = update_data.teacher_id or lesson.teacher_id
            
            self._check_scheduling_conflicts(
                new_teacher, new_date, new_start, new_end, new_room, lesson.school_id, lesson_id
            )
        
        for key, value in update_data.model_dump(exclude_unset=True).items():
            if hasattr(lesson, key) and key not in ['id', 'created_at', 'school_id']:
                setattr(lesson, key, value)
        
        self.db.commit()
        return lesson

    def cancel_lesson(self, lesson_id: uuid.UUID, reason: Optional[str] = None) -> Optional[Lesson]:
        """Cancel a lesson."""
        lesson = self.get_lesson_by_id(lesson_id)
        if not lesson:
            return None
        
        lesson.status = 'cancelled'
        lesson.cancellation_reason = reason
        self.db.commit()
        
        return lesson

    def start_lesson(self, lesson_id: uuid.UUID) -> Optional[Lesson]:
        """Mark lesson as in progress."""
        lesson = self.get_lesson_by_id(lesson_id)
        if not lesson:
            return None
        
        lesson.status = 'in_progress'
        lesson.actual_start_time = datetime.utcnow()
        self.db.commit()
        
        return lesson

    def complete_lesson(self, lesson_id: uuid.UUID) -> Optional[Lesson]:
        """Mark lesson as completed."""
        lesson = self.get_lesson_by_id(lesson_id)
        if not lesson:
            return None
        
        lesson.status = 'completed'
        lesson.actual_end_time = datetime.utcnow()
        self.db.commit()
        
        return lesson

    def get_teacher_schedule(self, teacher_id: uuid.UUID, date_from: date, date_to: date,
                            school_id: uuid.UUID) -> List[Lesson]:
        """Get teacher's schedule for a date range."""
        return self.db.execute(
            select(Lesson)
            .options(
                joinedload(Lesson.course),
                joinedload(Lesson.room)
            )
            .where(
                and_(
                    Lesson.school_id == school_id,
                    Lesson.teacher_id == teacher_id,
                    Lesson.date >= date_from,
                    Lesson.date <= date_to,
                    Lesson.status.in_(['scheduled', 'confirmed'])
                )
            )
            .order_by(Lesson.date.asc(), Lesson.start_time.asc())
        ).scalars().all()

    def get_student_schedule(self, student_id: uuid.UUID, date_from: date, date_to: date,
                            school_id: uuid.UUID) -> List[Lesson]:
        """Get student's schedule for a date range."""
        from solmaior_backend.db.models.core import LessonStudent
        return self.db.execute(
            select(Lesson)
            .options(
                joinedload(Lesson.teacher),
                joinedload(Lesson.course),
                joinedload(Lesson.room)
            )
            .join(LessonStudent, LessonStudent.lesson_id == Lesson.id)
            .where(
                and_(
                    Lesson.school_id == school_id,
                    LessonStudent.student_id == student_id,
                    Lesson.date >= date_from,
                    Lesson.date <= date_to,
                    Lesson.status.in_(['scheduled', 'confirmed', 'in_progress'])
                )
            )
            .order_by(Lesson.date.asc(), Lesson.start_time.asc())
        ).scalars().all()

    def get_lesson_stats(self, school_id: uuid.UUID, date_from: Optional[date] = None,
                        date_to: Optional[date] = None) -> LessonStats:
        """Get lesson statistics for the school."""
        query = select(Lesson).where(Lesson.school_id == school_id)
        
        if date_from:
            query = query.where(Lesson.date >= date_from)
        if date_to:
            query = query.where(Lesson.date <= date_to)
        
        lessons = self.db.execute(query).scalars().all()
        
        total_lessons = len(lessons)
        completed_lessons = len([l for l in lessons if l.status == 'completed'])
        cancelled_lessons = len([l for l in lessons if l.status == 'cancelled'])
        upcoming_lessons = len([l for l in lessons if l.status in ['scheduled', 'confirmed']])
        
        # Calculate average duration
        completed_with_times = [l for l in lessons if l.actual_start_time and l.actual_end_time]
        if completed_with_times:
            durations = [(l.actual_end_time - l.actual_start_time).total_seconds() / 3600 
                        for l in completed_with_times]
            average_duration = Decimal(str(sum(durations) / len(durations)))
        else:
            average_duration = Decimal('0')
        
        # Calculate attendance rate
        attendance_records = self.db.execute(
            select(Attendance).join(Lesson).where(Lesson.school_id == school_id)
        ).scalars().all()
        
        if attendance_records:
            present_count = len([a for a in attendance_records if a.status == 'present'])
            attendance_rate = Decimal(str(present_count / len(attendance_records)))
        else:
            attendance_rate = Decimal('0')
        
        return LessonStats(
            total_lessons=total_lessons,
            completed_lessons=completed_lessons,
            cancelled_lessons=cancelled_lessons,
            upcoming_lessons=upcoming_lessons,
            average_duration=average_duration,
            attendance_rate=attendance_rate
        )

    def _check_scheduling_conflicts(self, teacher_id: uuid.UUID, lesson_date: date,
                                   start_time: time, end_time: time, room_id: Optional[uuid.UUID],
                                   school_id: uuid.UUID, exclude_lesson_id: Optional[uuid.UUID] = None):
        """Check for scheduling conflicts."""
        # Check teacher conflicts
        teacher_conflicts = self.db.execute(
            select(Lesson).where(
                and_(
                    Lesson.school_id == school_id,
                    Lesson.teacher_id == teacher_id,
                    Lesson.date == lesson_date,
                    Lesson.status.in_(['scheduled', 'confirmed', 'in_progress']),
                    or_(
                        and_(Lesson.start_time <= start_time, Lesson.end_time > start_time),
                        and_(Lesson.start_time < end_time, Lesson.end_time >= end_time),
                        and_(Lesson.start_time >= start_time, Lesson.end_time <= end_time)
                    )
                )
            )
        ).scalars().all()
        
        if exclude_lesson_id:
            teacher_conflicts = [l for l in teacher_conflicts if l.id != exclude_lesson_id]
        
        if teacher_conflicts:
            raise ValueError("Teacher has a scheduling conflict")
        
        # Check room conflicts if room is specified
        if room_id:
            room_conflicts = self.db.execute(
                select(Lesson).where(
                    and_(
                        Lesson.school_id == school_id,
                        Lesson.room_id == room_id,
                        Lesson.date == lesson_date,
                        Lesson.status.in_(['scheduled', 'confirmed', 'in_progress']),
                        or_(
                            and_(Lesson.start_time <= start_time, Lesson.end_time > start_time),
                            and_(Lesson.start_time < end_time, Lesson.end_time >= end_time),
                            and_(Lesson.start_time >= start_time, Lesson.end_time <= end_time)
                        )
                    )
                )
            ).scalars().all()
            
            if exclude_lesson_id:
                room_conflicts = [l for l in room_conflicts if l.id != exclude_lesson_id]
            
            if room_conflicts:
                raise ValueError("Room has a scheduling conflict")


class AttendanceService:
    """Service for attendance management operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_attendance_by_id(self, attendance_id: uuid.UUID) -> Optional[Attendance]:
        """Get attendance record by ID."""
        return self.db.execute(
            select(Attendance)
            .options(
                joinedload(Attendance.lesson),
                joinedload(Attendance.student)
            )
            .where(Attendance.id == attendance_id)
        ).scalar_one_or_none()

    def get_attendance_by_lesson(self, lesson_id: uuid.UUID) -> List[Attendance]:
        """Get all attendance records for a lesson."""
        return self.db.execute(
            select(Attendance)
            .options(joinedload(Attendance.student))
            .where(Attendance.lesson_id == lesson_id)
            .order_by(Attendance.student.name)
        ).scalars().all()

    def get_student_attendance(self, student_id: uuid.UUID, school_id: uuid.UUID,
                              filters: Optional[AttendanceSearchRequest] = None,
                              page: int = 1, page_size: int = 20) -> tuple[List[Attendance], int]:
        """Get student attendance history."""
        query = select(Attendance).where(
            and_(Attendance.student_id == student_id, Attendance.school_id == school_id)
        )
        
        if filters:
            if filters.lesson_id:
                query = query.where(Attendance.lesson_id == filters.lesson_id)
            if filters.status:
                query = query.where(Attendance.status == filters.status)
            if filters.date_from:
                query = query.join(Lesson).where(Lesson.date >= filters.date_from)
            if filters.date_to:
                query = query.join(Lesson).where(Lesson.date <= filters.date_to)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query)
        
        # Apply pagination and ordering
        query = query.order_by(desc(Attendance.created_at))
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        attendance = self.db.execute(query).scalars().all()
        
        return list(attendance), total

    def mark_attendance(self, attendance_data: AttendanceCreate, school_id: uuid.UUID,
                       marked_by: uuid.UUID) -> Attendance:
        """Mark attendance for a lesson."""
        # Check if attendance already exists
        existing = self.db.execute(
            select(Attendance).where(
                and_(
                    Attendance.lesson_id == attendance_data.lesson_id,
                    Attendance.student_id == attendance_data.student_id
                )
            )
        ).scalar_one_or_none()
        
        if existing:
            # Update existing record
            for key, value in attendance_data.model_dump().items():
                if hasattr(existing, key) and key not in ['id', 'created_at', 'school_id']:
                    setattr(existing, key, value)
            existing.marked_by = marked_by
            attendance = existing
        else:
            # Create new record
            attendance = Attendance(
                id=uuid.uuid4(),
                school_id=school_id,
                marked_by=marked_by,
                **attendance_data.model_dump()
            )
            self.db.add(attendance)
        
        self.db.commit()
        return attendance

    def bulk_mark_attendance(self, lesson_id: uuid.UUID, attendance_records: List[Dict[str, Any]],
                            school_id: uuid.UUID, marked_by: uuid.UUID) -> List[Attendance]:
        """Mark attendance for multiple students in a lesson."""
        results = []
        
        for record in attendance_records:
            attendance_data = AttendanceCreate(
                lesson_id=lesson_id,
                student_id=record['student_id'],
                status=record['status'],
                check_in_time=record.get('check_in_time'),
                check_out_time=record.get('check_out_time'),
                notes=record.get('notes'),
                late_minutes=record.get('late_minutes', 0),
                excused=record.get('excused', False),
                excuse_reason=record.get('excuse_reason')
            )
            
            attendance = self.mark_attendance(attendance_data, school_id, marked_by)
            results.append(attendance)
        
        return results

    def update_attendance(self, attendance_id: uuid.UUID, update_data: AttendanceUpdate) -> Optional[Attendance]:
        """Update attendance record."""
        attendance = self.get_attendance_by_id(attendance_id)
        if not attendance:
            return None
        
        for key, value in update_data.model_dump(exclude_unset=True).items():
            if hasattr(attendance, key) and key not in ['id', 'created_at', 'school_id']:
                setattr(attendance, key, value)
        
        self.db.commit()
        return attendance

    def get_attendance_stats(self, student_id: uuid.UUID, school_id: uuid.UUID,
                           date_from: Optional[date] = None, date_to: Optional[date] = None) -> Dict[str, Any]:
        """Get attendance statistics for a student."""
        query = select(Attendance).join(Lesson).where(
            and_(Attendance.student_id == student_id, Attendance.school_id == school_id)
        )
        
        if date_from:
            query = query.where(Lesson.date >= date_from)
        if date_to:
            query = query.where(Lesson.date <= date_to)
        
        attendance_records = self.db.execute(query).scalars().all()
        
        total_classes = len(attendance_records)
        present_count = len([a for a in attendance_records if a.status == 'present'])
        absent_count = len([a for a in attendance_records if a.status == 'absent'])
        late_count = len([a for a in attendance_records if a.status == 'late'])
        excused_count = len([a for a in attendance_records if a.status == 'excused'])
        
        attendance_rate = Decimal(str(present_count / total_classes)) if total_classes > 0 else Decimal('0')
        
        return {
            'total_classes': total_classes,
            'present': present_count,
            'absent': absent_count,
            'late': late_count,
            'excused': excused_count,
            'attendance_rate': attendance_rate
        }


class HomeworkService:
    """Service for homework management operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_homework_by_id(self, homework_id: uuid.UUID) -> Optional[Homework]:
        """Get homework by ID with related data."""
        return self.db.execute(
            select(Homework)
            .options(
                joinedload(Homework.lesson).joinedload(Lesson.teacher),
                joinedload(Homework.student)
            )
            .where(Homework.id == homework_id)
        ).scalar_one_or_none()

    def get_homework_by_lesson(self, lesson_id: uuid.UUID) -> List[Homework]:
        """Get all homework for a lesson."""
        return self.db.execute(
            select(Homework)
            .options(joinedload(Homework.student))
            .where(Homework.lesson_id == lesson_id)
            .order_by(Homework.due_date.asc())
        ).scalars().all()

    def get_student_homework(self, student_id: uuid.UUID, school_id: uuid.UUID,
                            filters: Optional[HomeworkSearchRequest] = None,
                            page: int = 1, page_size: int = 20) -> tuple[List[Homework], int]:
        """Get student homework assignments."""
        query = select(Homework).where(
            and_(Homework.student_id == student_id, Homework.school_id == school_id)
        )
        
        if filters:
            if filters.lesson_id:
                query = query.where(Homework.lesson_id == filters.lesson_id)
            if filters.status:
                query = query.where(Homework.status == filters.status)
            if filters.priority:
                query = query.where(Homework.priority == filters.priority)
            if filters.date_from:
                query = query.where(Homework.due_date >= filters.date_from)
            if filters.date_to:
                query = query.where(Homework.due_date <= filters.date_to)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query)
        
        # Apply pagination and ordering
        query = query.order_by(Homework.due_date.asc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        homework = self.db.execute(query).scalars().all()
        
        return list(homework), total

    def create_homework(self, homework_data: HomeworkCreate, school_id: uuid.UUID,
                       assigned_by: uuid.UUID) -> Homework:
        """Create new homework assignment."""
        homework = Homework(
            id=uuid.uuid4(),
            school_id=school_id,
            assigned_by=assigned_by,
            **homework_data.model_dump()
        )
        
        self.db.add(homework)
        self.db.commit()
        
        return homework

    def bulk_create_homework(self, lesson_id: uuid.UUID, student_ids: List[uuid.UUID],
                            homework_template: HomeworkCreate, school_id: uuid.UUID,
                            assigned_by: uuid.UUID) -> List[Homework]:
        """Create homework for multiple students."""
        results = []
        
        for student_id in student_ids:
            homework_data = HomeworkCreate(
                lesson_id=lesson_id,
                student_id=student_id,
                **homework_template.model_dump(exclude={'lesson_id', 'student_id'})
            )
            
            homework = self.create_homework(homework_data, school_id, assigned_by)
            results.append(homework)
        
        return results

    def update_homework(self, homework_id: uuid.UUID, update_data: HomeworkUpdate) -> Optional[Homework]:
        """Update homework assignment."""
        homework = self.get_homework_by_id(homework_id)
        if not homework:
            return None
        
        for key, value in update_data.model_dump(exclude_unset=True).items():
            if hasattr(homework, key) and key not in ['id', 'created_at', 'school_id', 'assigned_by']:
                setattr(homework, key, value)
        
        self.db.commit()
        return homework

    def submit_homework(self, homework_id: uuid.UUID, submission_notes: Optional[str] = None) -> Optional[Homework]:
        """Submit homework assignment."""
        homework = self.get_homework_by_id(homework_id)
        if not homework:
            return None
        
        homework.status = 'submitted'
        homework.submitted_at = datetime.utcnow()
        homework.submission_notes = submission_notes
        self.db.commit()
        
        return homework

    def grade_homework(self, homework_id: uuid.UUID, grade: Decimal, feedback: Optional[str] = None) -> Optional[Homework]:
        """Grade homework assignment."""
        homework = self.get_homework_by_id(homework_id)
        if not homework:
            return None
        
        if grade > homework.max_grade:
            raise ValueError("Grade cannot exceed maximum grade")
        
        homework.grade = grade
        homework.feedback = feedback
        homework.graded_at = datetime.utcnow()
        homework.status = 'graded'
        self.db.commit()
        
        return homework

    def get_homework_stats(self, student_id: uuid.UUID, school_id: uuid.UUID,
                          date_from: Optional[date] = None, date_to: Optional[date] = None) -> Dict[str, Any]:
        """Get homework statistics for a student."""
        query = select(Homework).where(
            and_(Homework.student_id == student_id, Homework.school_id == school_id)
        )
        
        if date_from:
            query = query.where(Homework.due_date >= date_from)
        if date_to:
            query = query.where(Homework.due_date <= date_to)
        
        homework_records = self.db.execute(query).scalars().all()
        
        total_homework = len(homework_records)
        submitted_count = len([h for h in homework_records if h.status in ['submitted', 'graded', 'returned']])
        graded_count = len([h for h in homework_records if h.status in ['graded', 'returned']])
        
        completion_rate = Decimal(str(submitted_count / total_homework)) if total_homework > 0 else Decimal('0')
        
        # Calculate average grade
        graded_homework = [h for h in homework_records if h.grade is not None]
        if graded_homework:
            total_grade = sum(h.grade for h in graded_homework)
            average_grade = total_grade / len(graded_homework)
        else:
            average_grade = Decimal('0')
        
        return {
            'total_homework': total_homework,
            'submitted': submitted_count,
            'graded': graded_count,
            'completion_rate': completion_rate,
            'average_grade': average_grade
        }


class FeedbackService:
    """Service for feedback management operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_feedback_by_id(self, feedback_id: uuid.UUID) -> Optional[Feedback]:
        """Get feedback by ID with related data."""
        return self.db.execute(
            select(Feedback)
            .options(
                joinedload(Feedback.lesson),
                joinedload(Feedback.student),
                joinedload(Feedback.teacher)
            )
            .where(Feedback.id == feedback_id)
        ).scalar_one_or_none()

    def get_feedback_by_lesson(self, lesson_id: uuid.UUID) -> List[Feedback]:
        """Get all feedback for a lesson."""
        return self.db.execute(
            select(Feedback)
            .options(joinedload(Feedback.student))
            .where(Feedback.lesson_id == lesson_id)
            .order_by(Feedback.created_at.desc())
        ).scalars().all()

    def get_student_feedback(self, student_id: uuid.UUID, school_id: uuid.UUID,
                            filters: Optional[FeedbackSearchRequest] = None,
                            page: int = 1, page_size: int = 20) -> tuple[List[Feedback], int]:
        """Get student feedback history."""
        query = select(Feedback).where(
            and_(Feedback.student_id == student_id, Feedback.school_id == school_id)
        )
        
        if filters:
            if filters.teacher_id:
                query = query.where(Feedback.teacher_id == filters.teacher_id)
            if filters.lesson_id:
                query = query.where(Feedback.lesson_id == filters.lesson_id)
            if filters.rating_min:
                query = query.where(Feedback.rating >= filters.rating_min)
            if filters.rating_max:
                query = query.where(Feedback.rating <= filters.rating_max)
            if filters.date_from:
                query = query.where(Feedback.created_at >= filters.date_from)
            if filters.date_to:
                query = query.where(Feedback.created_at <= filters.date_to)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query)
        
        # Apply pagination and ordering
        query = query.order_by(desc(Feedback.created_at))
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        feedback = self.db.execute(query).scalars().all()
        
        return list(feedback), total

    def create_feedback(self, feedback_data: FeedbackCreate, school_id: uuid.UUID) -> Feedback:
        """Create new feedback."""
        feedback = Feedback(
            id=uuid.uuid4(),
            school_id=school_id,
            **feedback_data.model_dump()
        )
        
        self.db.add(feedback)
        self.db.commit()
        
        return feedback

    def update_feedback(self, feedback_id: uuid.UUID, update_data: FeedbackUpdate) -> Optional[Feedback]:
        """Update feedback record."""
        feedback = self.get_feedback_by_id(feedback_id)
        if not feedback:
            return None
        
        for key, value in update_data.model_dump(exclude_unset=True).items():
            if hasattr(feedback, key) and key not in ['id', 'created_at', 'school_id']:
                setattr(feedback, key, value)
        
        self.db.commit()
        return feedback

    def get_feedback_stats(self, student_id: uuid.UUID, school_id: uuid.UUID,
                          date_from: Optional[date] = None, date_to: Optional[date] = None) -> Dict[str, Any]:
        """Get feedback statistics for a student."""
        query = select(Feedback).where(
            and_(Feedback.student_id == student_id, Feedback.school_id == school_id)
        )
        
        if date_from:
            query = query.where(Feedback.created_at >= date_from)
        if date_to:
            query = query.where(Feedback.created_at <= date_to)
        
        feedback_records = self.db.execute(query).scalars().all()
        
        total_feedback = len(feedback_records)
        
        if total_feedback > 0:
            ratings = [f.rating for f in feedback_records]
            performance_ratings = [f.performance_rating for f in feedback_records]
            progress_ratings = [f.progress_rating for f in feedback_records]
            behavior_ratings = [f.behavior_rating for f in feedback_records]
            
            average_rating = sum(ratings) / len(ratings)
            average_performance = sum(performance_ratings) / len(performance_ratings)
            average_progress = sum(progress_ratings) / len(progress_ratings)
            average_behavior = sum(behavior_ratings) / len(behavior_ratings)
        else:
            average_rating = average_performance = average_progress = average_behavior = 0
        
        return {
            'total_feedback': total_feedback,
            'average_rating': average_rating,
            'average_performance_rating': average_performance,
            'average_progress_rating': average_progress,
            'average_behavior_rating': average_behavior
        }


class PedagogicalService:
    """Combined pedagogical service for comprehensive operations."""

    def __init__(self, db: Session):
        self.db = db
        self.lesson_service = LessonService(db)
        self.attendance_service = AttendanceService(db)
        self.homework_service = HomeworkService(db)
        self.feedback_service = FeedbackService(db)

    def get_student_progress_stats(self, student_id: uuid.UUID, school_id: uuid.UUID,
                                  date_from: Optional[date] = None, date_to: Optional[date] = None) -> StudentProgressStats:
        """Get comprehensive student progress statistics."""
        # Get lesson stats
        lessons = self.db.execute(
            select(Lesson).join(Attendance).where(
                and_(
                    Lesson.school_id == school_id,
                    Attendance.student_id == student_id,
                    Attendance.status == 'present'
                )
            )
        ).scalars().all()
        
        total_lessons = len(lessons)
        
        # Get attendance stats
        attendance_stats = self.attendance_service.get_attendance_stats(
            student_id, school_id, date_from, date_to
        )
        
        # Get homework stats
        homework_stats = self.homework_service.get_homework_stats(
            student_id, school_id, date_from, date_to
        )
        
        # Get feedback stats
        feedback_stats = self.feedback_service.get_feedback_stats(
            student_id, school_id, date_from, date_to
        )
        
        # Get last and next lesson dates
        last_lesson = self.db.execute(
            select(Lesson).join(Attendance).where(
                and_(
                    Lesson.school_id == school_id,
                    Attendance.student_id == student_id,
                    Lesson.status == 'completed'
                )
            ).order_by(desc(Lesson.date)).limit(1)
        ).scalar_one_or_none()
        
        from solmaior_backend.db.models.core import LessonStudent
        next_lesson = self.db.execute(
            select(Lesson)
            .join(LessonStudent, LessonStudent.lesson_id == Lesson.id)
            .where(
                and_(
                    Lesson.school_id == school_id,
                    LessonStudent.student_id == student_id,
                    Lesson.status.in_(['scheduled', 'confirmed']),
                    Lesson.date >= date.today()
                )
            ).order_by(Lesson.date.asc()).limit(1)
        ).scalar_one_or_none()

        return StudentProgressStats(
            total_lessons=total_lessons,
            attendance_rate=attendance_stats['attendance_rate'],
            homework_completion_rate=homework_stats['completion_rate'],
            average_grade=Decimal(str(homework_stats['average_grade'])),
            average_feedback_rating=Decimal(str(feedback_stats['average_rating'])),
            last_lesson_date=last_lesson.date if last_lesson else None,
            next_lesson_date=next_lesson.date if next_lesson else None
        )
