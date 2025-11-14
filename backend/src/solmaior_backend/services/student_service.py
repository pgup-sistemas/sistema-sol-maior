"""Student management service with business logic and validations."""

from __future__ import annotations

from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime, date
from sqlalchemy import or_, and_, func, case
from sqlalchemy.orm import Query

from solmaior_backend.extensions import db
from solmaior_backend.db.models.core import (
    Student, Guardian, StudentGuardian, Course, Contract, 
    Lesson, LessonStudent, Attendance, Payment, User
)
from solmaior_backend.api.schemas.students import (
    StudentCreate, StudentUpdate, StudentResponse
)


class StudentService:
    """Service for managing student-related operations."""
    
    def __init__(self, session):
        """Initialize service with database session."""
        self.session = session
    
    def get_students_query(self, school_id: UUID) -> Query:
        """Get base query for students with tenant filtering."""
        return self.session.query(Student).filter(Student.school_id == school_id)
    
    def apply_search_filter(self, query: Query, search_term: str) -> Query:
        """Apply search filter to students query."""
        search_pattern = f"%{search_term.lower()}%"
        return query.filter(
            or_(
                func.lower(Student.name).like(search_pattern),
                func.lower(Student.email).like(search_pattern),
                func.lower(Student.phone).like(search_pattern),
                Student.cpf.like(search_pattern.replace('-', '').replace('.', ''))
            )
        )
    
    def apply_course_filter(self, query: Query, course_id: UUID) -> Query:
        """Filter students by enrolled course."""
        return query.join(
            LessonStudent, LessonStudent.student_id == Student.id
        ).join(
            Lesson, Lesson.id == LessonStudent.lesson_id
        ).filter(
            Lesson.course_id == course_id
        ).distinct()
    
    def get_student_by_id(self, student_id: UUID, school_id: UUID) -> Optional[Student]:
        """Get student by ID with tenant validation."""
        return self.session.query(Student).filter(
            and_(
                Student.id == student_id,
                Student.school_id == school_id
            )
        ).first()
    
    def create_student(self, data: Dict[str, Any], school_id: UUID) -> Student:
        """Create a new student with validation."""
        # Validate required fields
        required_fields = ['name', 'date_of_birth']
        for field in required_fields:
            if not data.get(field):
                raise ValueError(f"Campo obrigatório: {field}")
        
        # Check for duplicate email or CPF
        if data.get('email'):
            existing = self.session.query(Student).filter(
                and_(
                    Student.school_id == school_id,
                    Student.email == data['email']
                )
            ).first()
            if existing:
                raise ValueError("Já existe um aluno com este e-mail")
        
        if data.get('cpf'):
            cpf_clean = data['cpf'].replace('-', '').replace('.', '').replace(' ', '')
            existing = self.session.query(Student).filter(
                and_(
                    Student.school_id == school_id,
                    Student.cpf == cpf_clean
                )
            ).first()
            if existing:
                raise ValueError("Já existe um aluno com este CPF")
        
        # Generate registration number
        registration_number = self._generate_registration_number(school_id)
        
        # Create student
        student = Student(
            school_id=school_id,
            registration_number=registration_number,
            name=data['name'],
            email=data.get('email'),
            phone=data.get('phone'),
            date_of_birth=date.fromisoformat(data['date_of_birth']),
            cpf=data.get('cpf', '').replace('-', '').replace('.', '').replace(' ', ''),
            rg=data.get('rg'),
            address=data.get('address'),
            city=data.get('city'),
            state=data.get('state'),
            zip_code=data.get('zip_code'),
            medical_info=data.get('medical_info'),
            allergies=data.get('allergies'),
            emergency_contact_name=data.get('emergency_contact_name'),
            emergency_contact_phone=data.get('emergency_contact_phone'),
            notes=data.get('notes')
        )
        
        self.session.add(student)
        return student
    
    def update_student(self, student: Student, data: Dict[str, Any]) -> Student:
        """Update student with validation."""
        # Check for duplicate email (if changed)
        if data.get('email') and data['email'] != student.email:
            existing = self.session.query(Student).filter(
                and_(
                    Student.school_id == student.school_id,
                    Student.email == data['email'],
                    Student.id != student.id
                )
            ).first()
            if existing:
                raise ValueError("Já existe um aluno com este e-mail")
        
        # Check for duplicate CPF (if changed)
        if data.get('cpf'):
            cpf_clean = data['cpf'].replace('-', '').replace('.', '').replace(' ', '')
            if cpf_clean != student.cpf:
                existing = self.session.query(Student).filter(
                    and_(
                        Student.school_id == student.school_id,
                        Student.cpf == cpf_clean,
                        Student.id != student.id
                    )
                ).first()
                if existing:
                    raise ValueError("Já existe um aluno com este CPF")
        
        # Update fields
        for field, value in data.items():
            if hasattr(student, field) and field != 'id' and field != 'school_id':
                if field == 'date_of_birth' and value:
                    value = date.fromisoformat(value)
                elif field == 'cpf' and value:
                    value = value.replace('-', '').replace('.', '').replace(' ', '')
                setattr(student, field, value)
        
        return student
    
    def change_student_status(self, student: Student, new_status: str) -> Student:
        """Change student status with business rules."""
        valid_statuses = ['active', 'inactive', 'graduated', 'suspended']
        
        if new_status not in valid_statuses:
            raise ValueError(f"Status inválido. Status válidos: {valid_statuses}")
        
        student.status = new_status
        return student
    
    def search_students(self, query: str, school_id: UUID, limit: int = 10) -> List[Student]:
        """Search students for autocomplete/dropdown."""
        search_pattern = f"%{query.lower()}%"
        return self.session.query(Student).filter(
            and_(
                Student.school_id == school_id,
                or_(
                    func.lower(Student.name).like(search_pattern),
                    func.lower(Student.email).like(search_pattern)
                )
            )
        ).order_by(Student.name).limit(limit).all()
    
    def get_student_guardians(self, student_id: UUID) -> List[Dict[str, Any]]:
        """Get guardians associated with student."""
        guardians = self.session.query(Guardian).join(
            StudentGuardian, Guardian.id == StudentGuardian.guardian_id
        ).filter(
            StudentGuardian.student_id == student_id
        ).all()
        
        return [
            {
                'id': g.id,
                'name': g.name,
                'relationship': g.relationship,
                'phone': g.phone,
                'email': g.email,
                'is_primary': sg.is_primary,
                'is_financial_responsible': sg.is_financial_responsible
            }
            for g in guardians
            for sg in [self.session.query(StudentGuardian).filter(
                and_(
                    StudentGuardian.student_id == student_id,
                    StudentGuardian.guardian_id == g.id
                )
            ).first()]
        ]
    
    def get_student_contracts(self, student_id: UUID) -> List[Contract]:
        """Get contracts for student."""
        return self.session.query(Contract).filter(
            Contract.student_id == student_id
        ).order_by(Contract.created_at.desc()).all()
    
    def get_student_lessons(self, student_id: UUID) -> List[Lesson]:
        """Get lessons for student."""
        return self.session.query(Lesson).join(
            LessonStudent, Lesson.id == LessonStudent.lesson_id
        ).filter(
            LessonStudent.student_id == student_id
        ).order_by(Lesson.date.desc(), Lesson.start_time.asc()).all()
    
    def get_student_payments(self, student_id: UUID) -> List[Payment]:
        """Get payment history for student."""
        return self.session.query(Payment).filter(
            Payment.student_id == student_id
        ).order_by(Payment.due_date.desc()).all()
    
    def get_student_attendance(self, student_id: UUID, limit: int = 50) -> List[Dict[str, Any]]:
        """Get attendance records for student."""
        attendance_records = self.session.query(Attendance).join(
            Lesson, Attendance.lesson_id == Lesson.id
        ).filter(
            Attendance.student_id == student_id
        ).order_by(Lesson.date.desc()).limit(limit).all()
        
        return [
            {
                'id': a.id,
                'lesson_date': a.lesson.date,
                'lesson_start_time': a.lesson.start_time,
                'status': a.status,
                'marked_at': a.marked_at,
                'justification': a.justification
            }
            for a in attendance_records
        ]
    
    def get_student_statistics(self, school_id: UUID) -> Dict[str, Any]:
        """Get student statistics for dashboard."""
        base_query = self.session.query(Student).filter(Student.school_id == school_id)
        
        # Total students
        total_students = base_query.count()
        
        # Active students
        active_students = base_query.filter(Student.status == 'active').count()
        
        # Students by status
        status_counts = dict(
            self.session.query(Student.status, func.count(Student.id))
            .filter(Student.school_id == school_id)
            .group_by(Student.status)
            .all()
        )
        
        # Recent registrations (last 30 days)
        thirty_days_ago = datetime.now().date().replace(day=1)
        recent_registrations = base_query.filter(
            Student.created_at >= thirty_days_ago
        ).count()
        
        # Students with overdue payments
        students_with_overdue = self.session.query(func.count(func.distinct(Payment.student_id))).filter(
            Payment.school_id == school_id,
            Payment.status == 'overdue'
        ).scalar()
        
        return {
            'total_students': total_students,
            'active_students': active_students,
            'inactive_students': status_counts.get('inactive', 0),
            'graduated_students': status_counts.get('graduated', 0),
            'suspended_students': status_counts.get('suspended', 0),
            'recent_registrations': recent_registrations,
            'students_with_overdue_payments': students_with_overdue or 0,
            'status_distribution': status_counts
        }
    
    def _generate_registration_number(self, school_id: UUID) -> str:
        """Generate unique registration number for student."""
        # Get current year
        current_year = datetime.now().year
        
        # Get count of students registered this year
        count = self.session.query(func.count(Student.id)).filter(
            Student.school_id == school_id,
            func.extract('year', Student.created_at) == current_year
        ).scalar()
        
        # Generate registration number: YYYY-SCH-#### (4 digits)
        sequential = count + 1
        registration_number = f"{current_year}-{school_id.hex[:8].upper()}-{sequential:04d}"
        
        # Ensure uniqueness
        existing = self.session.query(Student).filter(
            Student.registration_number == registration_number
        ).first()
        
        if existing:
            # If conflict, add suffix
            registration_number = f"{registration_number}-{sequential}"
        
        return registration_number