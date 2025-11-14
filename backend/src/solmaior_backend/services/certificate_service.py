"""Service for managing certificates."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID
import hashlib

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from solmaior_backend.db.models.extended import Certificate
from solmaior_backend.db.models.core import Student, Course, User
from solmaior_backend.services.base import TenantService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError


class CertificateService(TenantService):
    """Service for certificate management."""

    def create_certificate(
        self,
        student_id: UUID,
        course_id: UUID,
        issued_by_id: UUID,
        issue_date: date,
        hours_completed: int = 0,
        grade: Optional[Decimal] = None,
        template_used: Optional[str] = None,
        notes: Optional[str] = None,
        generate_pdf: bool = True,
    ) -> Certificate:
        """Create and issue a new certificate."""
        school_id = self._current_school_id()
        student_id = self._normalize_uuid(student_id, "student_id")
        course_id = self._normalize_uuid(course_id, "course_id")
        issued_by_id = self._normalize_uuid(issued_by_id, "issued_by_id")
        
        # Validate student
        student = self.session.get(Student, student_id)
        if not student or student.school_id != school_id:
            raise NotFoundError(f"Student {student_id} not found")
        
        # Validate course
        course = self.session.get(Course, course_id)
        if not course or course.school_id != school_id:
            raise NotFoundError(f"Course {course_id} not found")
        
        # Validate issuer
        issuer = self.session.get(User, issued_by_id)
        if not issuer or issuer.school_id != school_id:
            raise NotFoundError(f"User {issued_by_id} not found")
        
        # Validate hours
        if hours_completed < 0:
            raise ValidationError("Hours completed must be non-negative")
        
        # Validate grade
        if grade is not None and (grade < 0 or grade > 10):
            raise ValidationError("Grade must be between 0 and 10")
        
        # Generate unique certificate code
        code = self._generate_certificate_code(student_id, course_id, issue_date)
        
        # Generate validation URL
        validation_url = self._generate_validation_url(code)
        
        # Generate PDF URL placeholder
        pdf_url = f"/certificates/{code}.pdf" if generate_pdf else ""
        
        certificate = Certificate(
            school_id=school_id,
            student_id=student_id,
            course_id=course_id,
            issue_date=issue_date,
            code=code,
            validation_url=validation_url,
            hours_completed=hours_completed,
            grade=grade,
            pdf_file_url=pdf_url,
            template_used=template_used or "default",
            issued_by_id=issued_by_id,
            notes=notes,
        )
        
        self.session.add(certificate)
        self.session.flush()
        return certificate

    def get_certificate(self, certificate_id: UUID) -> Certificate:
        """Get a certificate by ID."""
        school_id = self._current_school_id()
        certificate_id = self._normalize_uuid(certificate_id, "certificate_id")
        
        certificate = self.session.execute(
            select(Certificate).where(
                Certificate.id == certificate_id,
                Certificate.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not certificate:
            raise NotFoundError(f"Certificate {certificate_id} not found")
        
        return certificate

    def get_certificate_by_code(self, code: str) -> Certificate:
        """Get a certificate by code (for public validation)."""
        certificate = self.session.execute(
            select(Certificate).where(Certificate.code == code)
        ).scalar_one_or_none()
        
        if not certificate:
            raise NotFoundError(f"Certificate with code {code} not found")
        
        return certificate

    def list_certificates(
        self,
        school_id: Optional[UUID] = None,
        page: int = 1,
        per_page: int = 20,
        student_name: Optional[str] = None,
        certificate_type: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        student_id: Optional[UUID] = None,
        course_id: Optional[UUID] = None,
        year: Optional[int] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ):
        """List certificates with filters."""
        if school_id is None:
            try:
                school_id = self._current_school_id()
            except ServiceError:
                return [], 0

        # Determine pagination
        if limit is None:
            limit = per_page
            offset = (page - 1) * per_page

        query = select(Certificate).where(Certificate.school_id == school_id)

        # Apply filters
        if student_id:
            query = query.where(Certificate.student_id == student_id)
        if course_id:
            query = query.where(Certificate.course_id == course_id)
        if year:
            query = query.where(
                Certificate.issue_date >= date(year, 1, 1),
                Certificate.issue_date <= date(year, 12, 31)
            )
        if student_name:
            query = query.join(Student, Certificate.student_id == Student.id).where(
                Student.name.ilike(f"%{student_name}%")
            )
        if certificate_type:
            query = query.join(Course, Certificate.course_id == Course.id).where(
                Course.name.ilike(f"%{certificate_type}%")
            )
        if date_from:
            query = query.where(Certificate.issue_date >= date_from)
        if date_to:
            query = query.where(Certificate.issue_date <= date_to)

        # Count total
        total = self.session.execute(
            select(func.count()).select_from(query.subquery())
        ).scalar_one()

        # Apply ordering and pagination
        query = query.order_by(Certificate.issue_date.desc())
        certificates = self.session.execute(
            query.offset(offset).limit(limit)
        ).scalars().all()

        # Return pagination object
        class PaginationResult:
            def __init__(self, items, total, page, per_page):
                self.items = items
                self.total = total
                self.page = page
                self.per_page = per_page
                self.pages = (total + per_page - 1) // per_page
        return PaginationResult(list(certificates), total, page, per_page)

    def update_certificate(self, certificate_id: UUID, **updates) -> Certificate:
        """Update a certificate (limited fields)."""
        certificate = self.get_certificate(certificate_id)
        
        allowed_fields = {"hours_completed", "grade", "notes", "pdf_file_url"}
        
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(certificate, field, value)
        
        self.session.flush()
        return certificate

    def validate_certificate(self, code: str) -> dict:
        """
        Validate a certificate by code (public endpoint).
        Returns certificate info if valid.
        """
        try:
            certificate = self.get_certificate_by_code(code)
            
            # Get related info
            student = self.session.get(Student, certificate.student_id)
            course = self.session.get(Course, certificate.course_id)
            issuer = self.session.get(User, certificate.issued_by_id)
            
            return {
                "valid": True,
                "certificate": certificate,
                "student_name": student.full_name if student else "Unknown",
                "course_name": course.name if course else "Unknown",
                "issued_by": issuer.full_name if issuer else "Unknown",
                "issue_date": certificate.issue_date,
                "hours": certificate.hours_completed,
                "grade": certificate.grade,
            }
        except NotFoundError:
            return {
                "valid": False,
                "message": "Certificate not found or invalid code",
            }

    def regenerate_pdf(
        self,
        certificate_id: UUID,
        template: Optional[str] = None,
        include_qr_code: bool = True,
    ) -> Certificate:
        """Regenerate PDF for a certificate."""
        certificate = self.get_certificate(certificate_id)
        
        if template:
            certificate.template_used = template
        
        # TODO: Integrate with PDF generation service
        # For now, just update the URL placeholder
        certificate.pdf_file_url = f"/certificates/{certificate.code}.pdf"
        
        self.session.flush()
        return certificate

    def get_certificate_stats(self) -> dict:
        """Get certificate statistics."""
        school_id = self._current_school_id()
        
        certificates = self.session.execute(
            select(Certificate).where(Certificate.school_id == school_id)
        ).scalars().all()
        
        total = len(certificates)
        
        # Group by course
        by_course = {}
        for cert in certificates:
            course = self.session.get(Course, cert.course_id)
            course_name = course.name if course else "Unknown"
            by_course[course_name] = by_course.get(course_name, 0) + 1
        
        # Group by year
        by_year = {}
        for cert in certificates:
            year = cert.issue_date.year
            by_year[year] = by_year.get(year, 0) + 1
        
        # Calculate averages
        grades = [cert.grade for cert in certificates if cert.grade is not None]
        avg_grade = sum(grades) / len(grades) if grades else None
        
        hours = [cert.hours_completed for cert in certificates]
        avg_hours = sum(hours) / len(hours) if hours else None
        
        stats = {
            "total_issued": total,
            "by_course": by_course,
            "by_year": by_year,
            "average_grade": avg_grade,
            "average_hours": avg_hours,
        }
        
        return stats

    # ===== HELPER METHODS =====

    def _generate_certificate_code(
        self,
        student_id: UUID,
        course_id: UUID,
        issue_date: date,
    ) -> str:
        """Generate a unique certificate code."""
        # Create hash from student, course, date, and timestamp
        data = f"{student_id}{course_id}{issue_date}{datetime.utcnow().isoformat()}"
        hash_obj = hashlib.sha256(data.encode())
        hash_hex = hash_obj.hexdigest()[:12].upper()
        
        # Format: CERT-YYYY-HASH
        year = issue_date.year
        code = f"CERT-{year}-{hash_hex}"
        
        # Ensure uniqueness
        existing = self.session.execute(
            select(Certificate).where(Certificate.code == code)
        ).scalar_one_or_none()
        
        if existing:
            # Add timestamp suffix
            code = f"{code}-{datetime.utcnow().strftime('%H%M%S')}"
        
        return code

    def _generate_validation_url(self, code: str) -> str:
        """Generate validation URL for certificate."""
        # TODO: Use actual domain from config
        base_url = "https://solmaior.app"
        return f"{base_url}/validate-certificate/{code}"
