"""Core entities service following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional, List, Dict, Any
from decimal import Decimal

from sqlalchemy import select, and_, or_, func, desc
from sqlalchemy.orm import Session, joinedload

from solmaior_backend.db.models.core import (
    School, User, Guardian, Student, StudentGuardian, 
    USER_ROLE_ENUM, STUDENT_STATUS_ENUM, GUARDIAN_RELATIONSHIP_ENUM
)
from solmaior_backend.api.schemas.students import StudentResponse, StudentCreate, StudentUpdate
from solmaior_backend.api.schemas.guardians import GuardianResponse, GuardianCreate, GuardianUpdate
from solmaior_backend.middleware.tenant import TenantService


class SchoolService:
    """Service for school management operations."""

    def __init__(self, db: Session):
        self.db = db
        self.tenant_service = TenantService(db)

    def get_school_by_id(self, school_id: uuid.UUID) -> Optional[School]:
        """Get school by ID."""
        return self.db.get(School, school_id)

    def get_school_by_tenant_code(self, tenant_code: str) -> Optional[School]:
        """Get school by tenant code."""
        return self.tenant_service.get_tenant_by_code(tenant_code)

    def create_school(self, school_data: Dict[str, Any]) -> School:
        """Create new school."""
        school = School(
            id=uuid.uuid4(),
            name=school_data['name'],
            tenant_code=school_data['tenant_code'],
            slug=school_data.get('slug'),
            address=school_data.get('address'),
            city=school_data.get('city'),
            state=school_data.get('state'),
            zip_code=school_data.get('zip_code'),
            country=school_data.get('country', 'BRA'),
            contact_email=school_data['contact_email'],
            contact_phone=school_data.get('contact_phone'),
            timezone=school_data.get('timezone', 'America/Sao_Paulo'),
            currency=school_data.get('currency', 'BRL'),
            locale=school_data.get('locale', 'pt_BR'),
            logo_url=school_data.get('logo_url'),
            website=school_data.get('website'),
            plan=school_data.get('plan', 'freemium'),
            max_students=school_data.get('max_students', 50),
            is_active=school_data.get('is_active', True),
            trial_ends_at=school_data.get('trial_ends_at')
        )
        
        self.db.add(school)
        self.db.commit()
        
        return school

    def update_school(self, school_id: uuid.UUID, update_data: Dict[str, Any]) -> Optional[School]:
        """Update school information."""
        school = self.get_school_by_id(school_id)
        if not school:
            return None
        
        for key, value in update_data.items():
            if hasattr(school, key) and key not in ['id', 'created_at']:
                setattr(school, key, value)
        
        self.db.commit()
        return school

    def get_school_stats(self, school_id: uuid.UUID) -> Dict[str, Any]:
        """Get comprehensive school statistics."""
        return self.tenant_service.get_tenant_stats(school_id)


class UserService:
    """Service for user management operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_user_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        """Get user by ID."""
        return self.db.get(User, user_id)

    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        return self.db.execute(
            select(User).where(User.email == email)
        ).scalar_one_or_none()

    def get_users_by_school(self, school_id: uuid.UUID, role: Optional[str] = None,
                           page: int = 1, page_size: int = 20) -> tuple[List[User], int]:
        """Get users by school with optional role filter."""
        query = select(User).where(User.school_id == school_id)
        
        if role:
            query = query.where(User.role == role)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query)
        
        # Apply pagination
        query = query.order_by(User.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        users = self.db.execute(query).scalars().all()
        
        return list(users), total

    def create_user(self, user_data: Dict[str, Any], school_id: uuid.UUID) -> User:
        """Create new user."""
        def hash_password(password: str) -> str:
            import bcrypt
            salt = bcrypt.gensalt(rounds=12)
            return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
        
        user = User(
            id=uuid.uuid4(),
            school_id=school_id,
            name=user_data['name'],
            email=user_data['email'],
            password_hash=hash_password(user_data['password']),
            role=user_data['role'],
            phone=user_data.get('phone'),
            cpf=user_data.get('cpf'),
            date_of_birth=user_data.get('date_of_birth'),
            avatar_url=user_data.get('avatar_url'),
            is_active=user_data.get('is_active', True),
            email_verified=user_data.get('email_verified', False)
        )
        
        self.db.add(user)
        self.db.commit()
        
        return user

    def update_user(self, user_id: uuid.UUID, update_data: Dict[str, Any]) -> Optional[User]:
        """Update user information."""
        user = self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Handle password update separately
        if 'password' in update_data:
            import bcrypt
            salt = bcrypt.gensalt(rounds=12)
            user.password_hash = bcrypt.hashpw(
                update_data['password'].encode('utf-8'), salt
            ).decode('utf-8')
            user.password_changed_at = datetime.utcnow()
            del update_data['password']
        
        for key, value in update_data.items():
            if hasattr(user, key) and key not in ['id', 'created_at', 'school_id']:
                setattr(user, key, value)
        
        self.db.commit()
        return user

    def deactivate_user(self, user_id: uuid.UUID) -> bool:
        """Deactivate user account."""
        user = self.get_user_by_id(user_id)
        if not user:
            return False
        
        user.is_active = False
        self.db.commit()
        return True

    def get_user_permissions(self, user: User) -> List[str]:
        """Get user permissions based on role."""
        from solmaior_backend.db.models.core import Role
        
        role = self.db.execute(
            select(Role).where(Role.name == user.role)
        ).scalar_one_or_none()
        
        return role.permissions if role else []


class GuardianService:
    """Service for guardian management operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_guardian_by_id(self, guardian_id: uuid.UUID) -> Optional[Guardian]:
        """Get guardian by ID."""
        return self.db.get(Guardian, guardian_id)

    def get_guardians_by_school(self, school_id: uuid.UUID, page: int = 1, 
                               page_size: int = 20) -> tuple[List[Guardian], int]:
        """Get guardians by school with pagination."""
        query = select(Guardian).where(Guardian.school_id == school_id)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query)
        
        # Apply pagination
        query = query.order_by(Guardian.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        guardians = self.db.execute(query).scalars().all()
        
        return list(guardians), total

    def create_guardian(self, guardian_data: GuardianCreate, school_id: uuid.UUID) -> Guardian:
        """Create new guardian."""
        guardian = Guardian(
            id=uuid.uuid4(),
            school_id=school_id,
            user_id=guardian_data.user_id,
            name=guardian_data.name,
            relationship=guardian_data.relationship,
            cpf=guardian_data.cpf,
            rg=guardian_data.rg,
            phone=guardian_data.phone,
            phone_secondary=guardian_data.phone_secondary,
            email=guardian_data.email,
            address=guardian_data.address,
            city=guardian_data.city,
            state=guardian_data.state,
            zip_code=guardian_data.zip_code,
            authorized_pickup=guardian_data.authorized_pickup,
            emergency_contact=guardian_data.emergency_contact
        )
        
        self.db.add(guardian)
        self.db.commit()
        
        return guardian

    def update_guardian(self, guardian_id: uuid.UUID, update_data: GuardianUpdate) -> Optional[Guardian]:
        """Update guardian information."""
        guardian = self.get_guardian_by_id(guardian_id)
        if not guardian:
            return None
        
        for key, value in update_data.model_dump(exclude_unset=True).items():
            if hasattr(guardian, key) and key not in ['id', 'created_at', 'school_id']:
                setattr(guardian, key, value)
        
        self.db.commit()
        return guardian

    def link_guardian_to_student(self, guardian_id: uuid.UUID, student_id: uuid.UUID,
                                is_primary: bool = False, is_financial_responsible: bool = False,
                                can_authorize_medical: bool = False) -> StudentGuardian:
        """Link guardian to student."""
        # Check if link already exists
        existing_link = self.db.execute(
            select(StudentGuardian).where(
                and_(
                    StudentGuardian.guardian_id == guardian_id,
                    StudentGuardian.student_id == student_id
                )
            )
        ).scalar_one_or_none()
        
        if existing_link:
            # Update existing link
            existing_link.is_primary = is_primary
            existing_link.is_financial_responsible = is_financial_responsible
            existing_link.can_authorize_medical = can_authorize_medical
            self.db.commit()
            return existing_link
        
        # Create new link
        link = StudentGuardian(
            id=uuid.uuid4(),
            student_id=student_id,
            guardian_id=guardian_id,
            is_primary=is_primary,
            is_financial_responsible=is_financial_responsible,
            can_authorize_medical=can_authorize_medical
        )
        
        self.db.add(link)
        self.db.commit()
        
        return link

    def unlink_guardian_from_student(self, guardian_id: uuid.UUID, student_id: uuid.UUID) -> bool:
        """Remove guardian-student link."""
        link = self.db.execute(
            select(StudentGuardian).where(
                and_(
                    StudentGuardian.guardian_id == guardian_id,
                    StudentGuardian.student_id == student_id
                )
            )
        ).scalar_one_or_none()
        
        if link:
            self.db.delete(link)
            self.db.commit()
            return True
        
        return False

    def get_guardian_students(self, guardian_id: uuid.UUID) -> List[Student]:
        """Get all students linked to a guardian."""
        students = self.db.execute(
            select(Student)
            .join(StudentGuardian)
            .where(StudentGuardian.guardian_id == guardian_id)
            .order_by(Student.name)
        ).scalars().all()
        
        return list(students)


class StudentService:
    """Service for student management operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_student_by_id(self, student_id: uuid.UUID) -> Optional[Student]:
        """Get student by ID with related data."""
        return self.db.execute(
            select(Student)
            .options(joinedload(Student.guardian_links).joinedload(StudentGuardian.guardian))
            .where(Student.id == student_id)
        ).scalar_one_or_none()

    def get_students_by_school(self, school_id: uuid.UUID, status: Optional[str] = None,
                              page: int = 1, page_size: int = 20) -> tuple[List[Student], int]:
        """Get students by school with optional status filter."""
        query = select(Student).where(Student.school_id == school_id)
        
        if status:
            query = query.where(Student.status == status)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query)
        
        # Apply pagination
        query = query.order_by(Student.name)
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        students = self.db.execute(query).scalars().all()
        
        return list(students), total

    def create_student(self, student_data: StudentCreate, school_id: uuid.UUID) -> Student:
        """Create new student."""
        # Generate registration number if not provided
        if not student_data.registration_number:
            year = datetime.now().year
            count = self.db.execute(
                select(func.count())
                .select_from(Student)
                .where(
                    and_(
                        Student.school_id == school_id,
                        Student.registration_number.like(f'{year}%')
                    )
                )
            ).scalar() + 1
            
            registration_number = f"{year}{count:04d}"
        else:
            registration_number = student_data.registration_number
        
        student = Student(
            id=uuid.uuid4(),
            school_id=school_id,
            user_id=student_data.user_id,
            registration_number=registration_number,
            name=student_data.name,
            date_of_birth=student_data.date_of_birth,
            email=student_data.email,
            phone=student_data.phone,
            cpf=student_data.cpf,
            rg=student_data.rg,
            address=student_data.address,
            city=student_data.city,
            state=student_data.state,
            zip_code=student_data.zip_code,
            status=student_data.status or 'active',
            enrollment_date=student_data.enrollment_date or date.today(),
            graduation_date=student_data.graduation_date,
            photo_url=student_data.photo_url,
            medical_info=student_data.medical_info,
            allergies=student_data.allergies,
            emergency_contact_name=student_data.emergency_contact_name,
            emergency_contact_phone=student_data.emergency_contact_phone,
            notes=student_data.notes
        )
        
        self.db.add(student)
        self.db.flush()  # Get student ID
        
        # Link guardians if provided
        if student_data.guardian_ids:
            for guardian_id in student_data.guardian_ids:
                link = StudentGuardian(
                    id=uuid.uuid4(),
                    student_id=student.id,
                    guardian_id=guardian_id,
                    is_primary=(guardian_id == student_data.guardian_ids[0])  # First is primary
                )
                self.db.add(link)
        
        self.db.commit()
        
        return student

    def update_student(self, student_id: uuid.UUID, update_data: StudentUpdate) -> Optional[Student]:
        """Update student information."""
        student = self.get_student_by_id(student_id)
        if not student:
            return None
        
        for key, value in update_data.model_dump(exclude_unset=True).items():
            if hasattr(student, key) and key not in ['id', 'created_at', 'school_id']:
                setattr(student, key, value)
        
        self.db.commit()
        return student

    def change_student_status(self, student_id: uuid.UUID, new_status: str) -> Optional[Student]:
        """Change student status."""
        student = self.get_student_by_id(student_id)
        if not student:
            return None
        
        if new_status not in ['active', 'inactive', 'graduated', 'suspended']:
            raise ValueError("Invalid student status")
        
        student.status = new_status
        
        # Set graduation date if graduating
        if new_status == 'graduated' and not student.graduation_date:
            student.graduation_date = date.today()
        
        self.db.commit()
        return student

    def search_students(self, school_id: uuid.UUID, query: str, page: int = 1,
                       page_size: int = 20) -> tuple[List[Student], int]:
        """Search students by name, email, or registration number."""
        search_pattern = f"%{query}%"
        
        sql_query = select(Student).where(
            and_(
                Student.school_id == school_id,
                or_(
                    Student.name.ilike(search_pattern),
                    Student.email.ilike(search_pattern),
                    Student.registration_number.ilike(search_pattern),
                    Student.cpf.ilike(search_pattern)
                )
            )
        )
        
        # Count total
        count_query = select(func.count()).select_from(sql_query.subquery())
        total = self.db.scalar(count_query)
        
        # Apply pagination
        sql_query = sql_query.order_by(Student.name)
        sql_query = sql_query.offset((page - 1) * page_size).limit(page_size)
        
        students = self.db.execute(sql_query).scalars().all()
        
        return list(students), total

    def get_student_guardians(self, student_id: uuid.UUID) -> List[Guardian]:
        """Get all guardians linked to a student."""
        guardians = self.db.execute(
            select(Guardian)
            .join(StudentGuardian)
            .where(StudentGuardian.student_id == student_id)
            .order_by(StudentGuardian.is_primary.desc(), Guardian.name)
        ).scalars().all()
        
        return list(guardians)
