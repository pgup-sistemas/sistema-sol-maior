"""Service for managing educational materials, purchases, and public resources."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session

from solmaior_backend.db.models.extended import (
    EducationalMaterial,
    MaterialPurchase,
    PublicResource,
)
from solmaior_backend.db.models.core import Student, Course, User, Payment
from solmaior_backend.services.base import TenantService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError


class EducationalMaterialService(TenantService):
    """Service for educational materials, purchases, and public resources."""

    # ===== EDUCATIONAL MATERIAL METHODS =====

    def create_material(
        self,
        title: str,
        file_url: str,
        uploaded_by_id: UUID,
        category: str = "sheet_music",
        description: Optional[str] = None,
        file_type: Optional[str] = None,
        thumbnail_url: Optional[str] = None,
        price: Decimal = Decimal("0.00"),
        is_paid: bool = False,
        visible_to_public: bool = False,
        visible_to_students: bool = True,
        course_id: Optional[UUID] = None,
        tags: Optional[list[str]] = None,
        file_size_bytes: Optional[int] = None,
    ) -> EducationalMaterial:
        """Create a new educational material."""
        school_id = self._current_school_id()
        uploaded_by_id = self._normalize_uuid(uploaded_by_id, "uploaded_by_id")
        
        # Validate uploader
        uploader = self.session.get(User, uploaded_by_id)
        if not uploader or uploader.school_id != school_id:
            raise NotFoundError(f"User {uploaded_by_id} not found")
        
        # Validate category
        valid_categories = ["sheet_music", "exercise", "theory", "video", "audio", "other"]
        if category not in valid_categories:
            raise ValidationError(f"Invalid category. Must be one of: {valid_categories}")
        
        # Validate course if provided
        if course_id:
            course_id = self._normalize_uuid(course_id, "course_id")
            course = self.session.get(Course, course_id)
            if not course or course.school_id != school_id:
                raise NotFoundError(f"Course {course_id} not found")
        
        # Validate price
        if price < 0:
            raise ValidationError("Price must be non-negative")
        
        material = EducationalMaterial(
            school_id=school_id,
            title=title,
            description=description,
            category=category,
            file_url=file_url,
            file_type=file_type,
            file_size_bytes=file_size_bytes,
            thumbnail_url=thumbnail_url,
            price=price,
            is_paid=is_paid,
            visible_to_public=visible_to_public,
            visible_to_students=visible_to_students,
            course_id=course_id,
            tags=tags or [],
            uploaded_by_id=uploaded_by_id,
            is_active=True,
        )
        
        self.session.add(material)
        self.session.flush()
        return material

    def get_material(self, material_id: UUID) -> EducationalMaterial:
        """Get a material by ID."""
        school_id = self._current_school_id()
        material_id = self._normalize_uuid(material_id, "material_id")
        
        material = self.session.execute(
            select(EducationalMaterial).where(
                EducationalMaterial.id == material_id,
                EducationalMaterial.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not material:
            raise NotFoundError(f"Material {material_id} not found")
        
        return material

    def list_materials(
        self,
        school_id: Optional[UUID] = None,
        page: int = 1,
        per_page: int = 20,
        material_type: Optional[str] = None,
        subject: Optional[str] = None,
        is_paid: Optional[bool] = None,
        search: Optional[str] = None,
        category: Optional[str] = None,
        course_id: Optional[UUID] = None,
        visible_to_public: Optional[bool] = None,
        is_active: bool = True,
        limit: Optional[int] = None,
        offset: int = 0,
    ):
        """List materials with pagination and filters."""
        if school_id is None:
            school_id = self._current_school_id()
        else:
            school_id = self._normalize_uuid(school_id, "school_id")

        # Handle legacy parameters for backward compatibility
        if category and not material_type:
            material_type = category
        if course_id and not subject:
            # If course_id is provided, get course name for subject filter
            course = self.session.get(Course, course_id)
            if course:
                subject = course.name

        # Calculate pagination
        if limit is None:
            limit = per_page
            offset = (page - 1) * per_page

        # Calculate pagination
        offset = (page - 1) * per_page
        limit = per_page

        query = select(EducationalMaterial).where(
            EducationalMaterial.school_id == school_id,
        )

        # Apply filters
        if is_active is not None:
            query = query.where(EducationalMaterial.is_active == is_active)

        if material_type:
            query = query.where(EducationalMaterial.category == material_type)

        if subject:
            # Filter by course name
            query = query.join(Course, EducationalMaterial.course_id == Course.id).where(
                Course.name.ilike(f"%{subject}%")
            )

        if is_paid is not None:
            query = query.where(EducationalMaterial.is_paid == is_paid)

        if visible_to_public is not None:
            query = query.where(EducationalMaterial.visible_to_public == visible_to_public)

        if search:
            query = query.where(
                or_(
                    EducationalMaterial.title.ilike(f"%{search}%"),
                    EducationalMaterial.description.ilike(f"%{search}%")
                )
            )

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()

        # Get items
        query = query.order_by(EducationalMaterial.created_at.desc()).limit(limit).offset(offset)
        materials = list(self.session.execute(query).scalars().all())

        # Return pagination object
        class PaginationResult:
            def __init__(self, items, total, page, per_page):
                self.items = items
                self.total = total
                self.page = page
                self.per_page = per_page
                self.pages = (total + per_page - 1) // per_page

            @property
            def has_prev(self):
                return self.page > 1

            @property
            def has_next(self):
                return self.page < self.pages

            @property
            def prev_num(self):
                return self.page - 1 if self.has_prev else None

            @property
            def next_num(self):
                return self.page + 1 if self.has_next else None

            def iter_pages(self, left_edge=2, left_current=2, right_current=5, right_edge=2):
                """Iterate over page numbers for pagination."""
                last = 0
                for num in range(1, self.pages + 1):
                    if num <= left_edge or \
                       (num > self.page - left_current - 1 and num < self.page + right_current) or \
                       num > self.pages - right_edge:
                        if last + 1 != num:
                            yield None
                        yield num
                        last = num

        return PaginationResult(materials, total, page, per_page)

    def update_material(self, material_id: UUID, **updates) -> EducationalMaterial:
        """Update a material."""
        material = self.get_material(material_id)
        
        allowed_fields = {
            "title", "description", "category", "thumbnail_url", "price",
            "is_paid", "visible_to_public", "visible_to_students",
            "course_id", "tags", "is_active"
        }
        
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(material, field, value)
        
        self.session.flush()
        return material

    def track_download(self, material_id: UUID) -> EducationalMaterial:
        """Track a material download."""
        material = self.get_material(material_id)
        material.download_count += 1
        self.session.flush()
        return material

    def check_access(
        self,
        material_id: UUID,
        user_id: UUID,
    ) -> dict:
        """
        Check if a user has access to download a material.
        Returns dict with access status and reason.
        """
        material = self.get_material(material_id)
        user_id = self._normalize_uuid(user_id, "user_id")
        
        # Check if user exists
        user = self.session.get(User, user_id)
        if not user:
            return {"has_access": False, "reason": "User not found"}
        
        # Admin/teacher always have access
        if user.role in ["admin", "teacher", "secretary"]:
            return {"has_access": True, "reason": "Staff access"}
        
        # Check if material is free
        if not material.is_paid:
            if material.visible_to_students:
                return {"has_access": True, "reason": "Free material"}
            elif material.visible_to_public:
                return {"has_access": True, "reason": "Public material"}
        
        # Check if user is a student and has purchased
        if user.role == "student":
            student = self.session.execute(
                select(Student).where(Student.user_id == user_id)
            ).scalar_one_or_none()
            
            if student:
                # Check if purchased
                purchase = self.session.execute(
                    select(MaterialPurchase).where(
                        MaterialPurchase.material_id == material_id,
                        MaterialPurchase.student_id == student.id,
                    )
                ).scalar_one_or_none()
                
                if purchase:
                    return {"has_access": True, "reason": "Purchased"}
        
        return {"has_access": False, "reason": "Payment required"}

    # ===== MATERIAL PURCHASE METHODS =====

    def create_purchase(
        self,
        material_id: UUID,
        student_id: UUID,
        payment_id: UUID,
    ) -> MaterialPurchase:
        """Record a material purchase."""
        material = self.get_material(material_id)
        student_id = self._normalize_uuid(student_id, "student_id")
        payment_id = self._normalize_uuid(payment_id, "payment_id")
        
        # Validate student
        student = self.session.get(Student, student_id)
        if not student or student.school_id != material.school_id:
            raise NotFoundError(f"Student {student_id} not found")
        
        # Validate payment
        payment = self.session.get(Payment, payment_id)
        if not payment or payment.school_id != material.school_id:
            raise NotFoundError(f"Payment {payment_id} not found")
        
        # Check if already purchased
        existing = self.session.execute(
            select(MaterialPurchase).where(
                MaterialPurchase.material_id == material_id,
                MaterialPurchase.student_id == student_id,
            )
        ).scalar_one_or_none()
        
        if existing:
            raise ValidationError("Material already purchased by this student")
        
        purchase = MaterialPurchase(
            material_id=material_id,
            student_id=student_id,
            payment_id=payment_id,
            amount=material.price,
        )
        
        self.session.add(purchase)
        self.session.flush()
        return purchase

    def list_purchases(
        self,
        student_id: Optional[UUID] = None,
        material_id: Optional[UUID] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[MaterialPurchase], int]:
        """List material purchases."""
        school_id = self._current_school_id()
        
        # Join with material to filter by school
        query = select(MaterialPurchase).join(EducationalMaterial).where(
            EducationalMaterial.school_id == school_id
        )
        
        if student_id:
            student_id = self._normalize_uuid(student_id, "student_id")
            query = query.where(MaterialPurchase.student_id == student_id)
        
        if material_id:
            material_id = self._normalize_uuid(material_id, "material_id")
            query = query.where(MaterialPurchase.material_id == material_id)
        
        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()
        
        # Get items
        query = query.order_by(MaterialPurchase.purchased_at.desc()).limit(limit).offset(offset)
        purchases = list(self.session.execute(query).scalars().all())
        
        return purchases, total

    # ===== PUBLIC RESOURCE METHODS =====

    def create_public_resource(
        self,
        title: str,
        resource_type: str,
        uploaded_by_id: UUID,
        description: Optional[str] = None,
        file_url: Optional[str] = None,
        external_url: Optional[str] = None,
        thumbnail_url: Optional[str] = None,
        tags: Optional[list[str]] = None,
        published: bool = True,
    ) -> PublicResource:
        """Create a public resource."""
        school_id = self._current_school_id()
        uploaded_by_id = self._normalize_uuid(uploaded_by_id, "uploaded_by_id")
        
        # Validate uploader
        uploader = self.session.get(User, uploaded_by_id)
        if not uploader or uploader.school_id != school_id:
            raise NotFoundError(f"User {uploaded_by_id} not found")
        
        # Validate resource type
        valid_types = ["pdf", "video", "audio", "link", "article"]
        if resource_type not in valid_types:
            raise ValidationError(f"Invalid resource type. Must be one of: {valid_types}")
        
        # Validate URLs
        if not file_url and not external_url:
            raise ValidationError("Must provide either file_url or external_url")
        
        resource = PublicResource(
            school_id=school_id,
            title=title,
            description=description,
            resource_type=resource_type,
            file_url=file_url,
            external_url=external_url,
            thumbnail_url=thumbnail_url,
            tags=tags or [],
            uploaded_by_id=uploaded_by_id,
            published=published,
            published_at=datetime.utcnow() if published else None,
        )
        
        self.session.add(resource)
        self.session.flush()
        return resource

    def get_public_resource(self, resource_id: UUID) -> PublicResource:
        """Get a public resource by ID."""
        school_id = self._current_school_id()
        resource_id = self._normalize_uuid(resource_id, "resource_id")
        
        resource = self.session.execute(
            select(PublicResource).where(
                PublicResource.id == resource_id,
                PublicResource.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not resource:
            raise NotFoundError(f"Public resource {resource_id} not found")
        
        return resource

    def list_public_resources(
        self,
        resource_type: Optional[str] = None,
        published_only: bool = True,
        tags: Optional[list[str]] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[PublicResource], int]:
        """List public resources."""
        school_id = self._current_school_id()
        
        query = select(PublicResource).where(PublicResource.school_id == school_id)
        
        if published_only:
            query = query.where(PublicResource.published == True)
        
        if resource_type:
            query = query.where(PublicResource.resource_type == resource_type)
        
        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()
        
        # Get items
        query = query.order_by(PublicResource.created_at.desc()).limit(limit).offset(offset)
        resources = list(self.session.execute(query).scalars().all())
        
        return resources, total

    def update_public_resource(self, resource_id: UUID, **updates) -> PublicResource:
        """Update a public resource."""
        resource = self.get_public_resource(resource_id)
        
        allowed_fields = {
            "title", "description", "resource_type", "file_url",
            "external_url", "thumbnail_url", "tags", "published"
        }
        
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(resource, field, value)
                
                # Update published_at if publishing
                if field == "published" and value and not resource.published_at:
                    resource.published_at = datetime.utcnow()
        
        self.session.flush()
        return resource

    def track_view(self, resource_id: UUID) -> PublicResource:
        """Track a resource view."""
        resource = self.get_public_resource(resource_id)
        resource.views_count += 1
        self.session.flush()
        return resource

    # ===== STATISTICS =====

    def get_material_stats(self) -> dict:
        """Get material statistics."""
        school_id = self._current_school_id()
        
        materials = self.session.execute(
            select(EducationalMaterial).where(
                EducationalMaterial.school_id == school_id
            )
        ).scalars().all()
        
        purchases = self.session.execute(
            select(MaterialPurchase).join(EducationalMaterial).where(
                EducationalMaterial.school_id == school_id
            )
        ).scalars().all()
        
        total = len(materials)
        free = sum(1 for m in materials if not m.is_paid)
        paid = sum(1 for m in materials if m.is_paid)
        public = sum(1 for m in materials if m.visible_to_public)
        
        total_downloads = sum(m.download_count for m in materials)
        total_purchases = len(purchases)
        total_revenue = sum(p.amount for p in purchases)
        
        # Group by category
        by_category = {}
        for m in materials:
            by_category[m.category] = by_category.get(m.category, 0) + 1
        
        stats = {
            "total_materials": total,
            "free_count": free,
            "paid_count": paid,
            "public_count": public,
            "total_downloads": total_downloads,
            "total_purchases": total_purchases,
            "total_revenue": total_revenue,
            "by_category": by_category,
        }
        
        return stats
