from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy import and_, or_, func
from sqlalchemy.orm import Session

from solmaior_backend.db.models.core import Course, Lesson, Teacher, User
from solmaior_backend.db.models.extended import (
    EducationalMaterial,
    Recital,
    Testimonial,
)
from solmaior_backend.db.models.public import (
    TrialLessonRequest,
    ContactRequest,
    PortalSettings,
    PortalAnalytics,
)


class PublicPortalService:
    """Service for public portal data and management."""

    def __init__(self, db: Session, school_id: Optional[str] = None):
        self.db = db
        self.school_id = school_id

    def get_landing_page_data(self, school_id: Optional[str] = None) -> Dict:
        """Get data for landing page."""
        school_id = school_id or self.school_id

        settings = self.get_portal_settings(school_id=school_id)

        courses_query = self.db.query(Course).filter(Course.is_active.is_(True))
        teachers_query = self.db.query(Teacher).filter(Teacher.is_active.is_(True))
        testimonials_query = self.db.query(Testimonial).filter(Testimonial.is_published.is_(True))
        recitals_query = self.db.query(Recital).filter(
            and_(Recital.status == "published", Recital.date >= datetime.utcnow())
        )

        if school_id:
            courses_query = courses_query.filter(Course.school_id == school_id)
            teachers_query = teachers_query.filter(Teacher.school_id == school_id)
            testimonials_query = testimonials_query.filter(Testimonial.school_id == school_id)
            recitals_query = recitals_query.filter(Recital.school_id == school_id)

        featured_courses = courses_query.order_by(Course.display_order).limit(6).all()
        featured_teachers = teachers_query.order_by(Teacher.hire_date.desc()).limit(4).all()
        testimonials = testimonials_query.order_by(Testimonial.created_at.desc()).limit(3).all()
        upcoming_recitals = recitals_query.order_by(Recital.date).limit(3).all()

        students_query = self.db.query(func.count(User.id)).filter(User.role == "student")
        teachers_count_query = self.db.query(func.count(Teacher.id)).filter(Teacher.is_active.is_(True))
        courses_count_query = self.db.query(func.count(Course.id)).filter(Course.is_active.is_(True))

        if school_id:
            students_query = students_query.filter(User.school_id == school_id)
            teachers_count_query = teachers_count_query.filter(Teacher.school_id == school_id)
            courses_count_query = courses_count_query.filter(Course.school_id == school_id)

        total_students = students_query.scalar() or 0
        total_teachers = teachers_count_query.scalar() or 0
        total_courses = courses_count_query.scalar() or 0

        return {
            "settings": settings,
            "featured_courses": featured_courses,
            "featured_teachers": featured_teachers,
            "testimonials": testimonials,
            "upcoming_recitals": upcoming_recitals,
            "stats": {
                "total_students": total_students,
                "total_teachers": total_teachers,
                "total_courses": total_courses,
            },
        }

    def get_about_page_data(self) -> Dict:
        """Get data for about page."""
        settings = self.get_portal_settings()

        # Get all active teachers for team section
        teachers = (
            self.db.query(Teacher)
            .filter(Teacher.is_active == True)
            .order_by(Teacher.hire_date.desc())
            .all()
        )

        return {
            'settings': settings,
            'teachers': teachers
        }

    def get_courses_page_data(self, page: int = 1, instrument: Optional[str] = None,
                            level: Optional[str] = None, search: Optional[str] = None) -> Dict:
        """Get data for courses page with filters."""
        per_page = 12
        offset = (page - 1) * per_page

        query = self.db.query(Course).filter(Course.is_active == True)

        # Apply filters
        if instrument:
            query = query.filter(Course.instrument.ilike(f'%{instrument}%'))
        if level:
            query = query.filter(Course.level == level)
        if search:
            query = query.filter(
                or_(
                    Course.name.ilike(f'%{search}%'),
                    Course.description.ilike(f'%{search}%'),
                    Course.instrument.ilike(f'%{search}%')
                )
            )

        total = query.count()
        courses = query.offset(offset).limit(per_page).all()

        # Get unique instruments for filter
        instruments = (
            self.db.query(Course.instrument)
            .filter(Course.is_active == True)
            .distinct()
            .order_by(Course.instrument)
            .all()
        )
        instruments = [i[0] for i in instruments]

        return {
            'courses': courses,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            },
            'filters': {
                'instrument': instrument,
                'level': level,
                'search': search,
                'available_instruments': instruments,
                'available_levels': ['beginner', 'intermediate', 'advanced']
            }
        }

    def get_teachers_page_data(self) -> Dict:
        """Get data for teachers page."""
        teachers = (
            self.db.query(Teacher)
            .filter(Teacher.is_active == True)
            .order_by(Teacher.hire_date.desc())
            .all()
        )

        # Get teacher stats (courses taught, students, rating)
        teacher_stats = {}
        for teacher in teachers:
            # Count courses
            course_count = (
                self.db.query(func.count())
                .select_from(Teacher.__table__.join(Course.__table__))
                .filter(Teacher.id == teacher.id)
                .scalar()
            ) or 0

            # Count students (through lessons)
            student_count = (
                self.db.query(func.count(func.distinct(User.id)))
                .select_from(User.__table__.join(Lesson.__table__, User.id == Lesson.student_id))
                .filter(Lesson.teacher_id == teacher.id)
                .scalar()
            ) or 0

            # Average rating from feedback (TODO: implement when StudentFeedback model exists)
            avg_rating = 0  # Placeholder until feedback system is implemented

            teacher_stats[teacher.id] = {
                'course_count': course_count,
                'student_count': student_count,
                'avg_rating': round(avg_rating, 1) if avg_rating else 0
            }

        return {
            'teachers': teachers,
            'teacher_stats': teacher_stats
        }

    def get_recitals_page_data(self) -> Dict:
        """Get data for recitals page."""
        # Upcoming recitals
        upcoming = (
            self.db.query(Recital)
            .filter(
                and_(
                    Recital.status == 'published',
                    Recital.date >= datetime.utcnow()
                )
            )
            .order_by(Recital.date)
            .all()
        )

        # Past recitals with recordings
        past = (
            self.db.query(Recital)
            .filter(
                and_(
                    Recital.status == 'completed',
                    Recital.program_pdf_url.isnot(None)
                )
            )
            .order_by(Recital.date.desc())
            .limit(10)
            .all()
        )

        return {
            'upcoming_recitals': upcoming,
            'past_recitals': past
        }

    def get_library_page_data(self, page: int = 1, category: Optional[str] = None,
                            search: Optional[str] = None) -> Dict:
        """Get data for public library page."""
        per_page = 20
        offset = (page - 1) * per_page

        query = (
            self.db.query(EducationalMaterial)
            .filter(
                and_(
                    EducationalMaterial.is_active == True,
                    EducationalMaterial.visible_to_public == True
                )
            )
        )

        # Apply filters
        if category:
            query = query.filter(EducationalMaterial.category == category)
        if search:
            query = query.filter(
                or_(
                    EducationalMaterial.title.ilike(f'%{search}%'),
                    EducationalMaterial.description.ilike(f'%{search}%')
                )
            )

        total = query.count()
        materials = query.offset(offset).limit(per_page).all()

        # Get categories for filter
        categories = (
            self.db.query(EducationalMaterial.category)
            .filter(
                and_(
                    EducationalMaterial.is_active == True,
                    EducationalMaterial.visible_to_public == True
                )
            )
            .distinct()
            .all()
        )
        categories = [c[0] for c in categories]

        return {
            'materials': materials,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            },
            'filters': {
                'category': category,
                'search': search,
                'available_categories': categories
            }
        }

    def create_trial_lesson_request(
        self,
        name: str,
        email: str,
        phone: str,
        age: int,
        instrument: str,
        preferred_day: str,
        preferred_time: str,
        message: str,
        *,
        school_id: Optional[str] = None,
    ) -> bool:
        """Create a trial lesson request."""
        try:
            school_id = school_id or self.school_id
            request = TrialLessonRequest(
                name=name,
                email=email,
                phone=phone,
                age=age,
                instrument=instrument,
                preferred_day=preferred_day,
                preferred_time=preferred_time,
                message=message,
                status='pending',
                school_id=school_id,
            )
            self.db.add(request)
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False

    def create_contact_request(
        self,
        name: str,
        email: str,
        phone: str,
        subject: str,
        message: str,
        *,
        school_id: Optional[str] = None,
    ) -> bool:
        """Create a contact request."""
        try:
            school_id = school_id or self.school_id
            request = ContactRequest(
                name=name,
                email=email,
                phone=phone,
                subject=subject,
                message=message,
                status='pending',
                school_id=school_id,
            )
            self.db.add(request)
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False

    def get_portal_settings(self, school_id: Optional[str] = None) -> PortalSettings:
        """Get portal settings for a specific school (fallback to defaults)."""
        school_id = school_id or self.school_id

        query = self.db.query(PortalSettings)
        if school_id:
            settings = query.filter(PortalSettings.school_id == school_id).first()
        else:
            settings = query.order_by(PortalSettings.updated_at.desc()).first()

        if not settings:
            settings = self._get_default_settings()
        return settings

    def update_portal_settings(
        self,
        hero_title: str,
        hero_subtitle: str,
        hero_cta_text: str,
        about_content: str,
        contact_email: str,
        contact_phone: str,
        *,
        school_id: Optional[str] = None,
    ) -> bool:
        """Update portal settings."""
        try:
            school_id = school_id or self.school_id

            query = self.db.query(PortalSettings)
            if school_id:
                settings = query.filter(PortalSettings.school_id == school_id).first()
            else:
                settings = query.first()

            if not settings:
                settings = PortalSettings()
                self.db.add(settings)

            settings.school_id = school_id
            settings.hero_title = hero_title
            settings.hero_subtitle = hero_subtitle
            settings.hero_cta_text = hero_cta_text
            settings.about_content = about_content
            settings.contact_email = contact_email
            settings.contact_phone = contact_phone
            settings.updated_at = datetime.utcnow()

            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False

    def get_testimonials(self) -> List[Testimonial]:
        """Get all testimonials."""
        return (
            self.db.query(Testimonial)
            .order_by(Testimonial.created_at.desc())
            .all()
        )

    def create_testimonial(self, customer_name: str, customer_role: str, testimonial_text: str, rating: int) -> bool:
        """Create a new testimonial."""
        try:
            testimonial = Testimonial(
                customer_name=customer_name,
                customer_role=customer_role,
                testimonial_text=testimonial_text,
                rating=rating,
                is_published=False
            )
            self.db.add(testimonial)
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False

    def update_testimonial(self, testimonial_id: str, customer_name: str, customer_role: str,
                          testimonial_text: str, rating: int) -> bool:
        """Update testimonial."""
        try:
            testimonial = self.db.query(Testimonial).filter(Testimonial.id == testimonial_id).first()
            if testimonial:
                testimonial.customer_name = customer_name
                testimonial.customer_role = customer_role
                testimonial.testimonial_text = testimonial_text
                testimonial.rating = rating
                self.db.commit()
                return True
            return False
        except Exception:
            self.db.rollback()
            return False

    def delete_testimonial(self, testimonial_id: str) -> bool:
        """Delete testimonial."""
        try:
            testimonial = self.db.query(Testimonial).filter(Testimonial.id == testimonial_id).first()
            if testimonial:
                self.db.delete(testimonial)
                self.db.commit()
                return True
            return False
        except Exception:
            self.db.rollback()
            return False

    def get_portal_stats(self, school_id: Optional[str] = None) -> Dict:
        """Get portal statistics for admin."""
        school_id = school_id or self.school_id

        trial_query = self.db.query(func.count(TrialLessonRequest.id))
        contact_query = self.db.query(func.count(ContactRequest.id))

        if school_id:
            trial_query = trial_query.filter(TrialLessonRequest.school_id == school_id)
            contact_query = contact_query.filter(ContactRequest.school_id == school_id)

        trial_requests = trial_query.scalar() or 0
        contact_requests = contact_query.scalar() or 0

        return {
            'trial_lesson_requests': trial_requests,
            'contact_requests': contact_requests,
            'total_requests': trial_requests + contact_requests
        }

    def get_trial_lesson_requests(
        self,
        status_filter: Optional[str] = None,
        school_id: Optional[str] = None,
    ) -> List[TrialLessonRequest]:
        """Get trial lesson requests with optional status filter."""
        query = self.db.query(TrialLessonRequest)

        if status_filter and status_filter != 'all':
            query = query.filter(TrialLessonRequest.status == status_filter)

        school_id = school_id or self.school_id
        if school_id:
            query = query.filter(TrialLessonRequest.school_id == school_id)

        return query.order_by(TrialLessonRequest.created_at.desc()).all()

    def get_contact_requests(
        self,
        status_filter: Optional[str] = None,
        school_id: Optional[str] = None,
    ) -> List[ContactRequest]:
        """Get contact requests with optional status filter."""
        query = self.db.query(ContactRequest)

        if status_filter and status_filter != 'all':
            query = query.filter(ContactRequest.status == status_filter)

        school_id = school_id or self.school_id
        if school_id:
            query = query.filter(ContactRequest.school_id == school_id)

        return query.order_by(ContactRequest.created_at.desc()).all()

    def get_trial_lesson_request(
        self,
        request_id: str,
        *,
        school_id: Optional[str] = None,
    ) -> Optional[TrialLessonRequest]:
        """Get specific trial lesson request."""
        school_id = school_id or self.school_id
        query = self.db.query(TrialLessonRequest).filter(TrialLessonRequest.id == request_id)
        if school_id:
            query = query.filter(TrialLessonRequest.school_id == school_id)
        return query.first()

    def get_contact_request(
        self,
        request_id: str,
        *,
        school_id: Optional[str] = None,
    ) -> Optional[ContactRequest]:
        """Get specific contact request."""
        school_id = school_id or self.school_id
        query = self.db.query(ContactRequest).filter(ContactRequest.id == request_id)
        if school_id:
            query = query.filter(ContactRequest.school_id == school_id)
        return query.first()

    def mark_trial_request_contacted(self, request_id: str, user_id: str, notes: Optional[str] = None) -> bool:
        """Mark trial request as contacted."""
        try:
            query = self.db.query(TrialLessonRequest).filter(TrialLessonRequest.id == request_id)
            if self.school_id:
                query = query.filter(TrialLessonRequest.school_id == self.school_id)
            request = query.first()
            if request:
                request.status = 'contacted'
                request.contacted_at = datetime.utcnow()
                request.contacted_by = user_id
                if notes:
                    request.notes = notes
                self.db.commit()
                return True
            return False
        except Exception:
            self.db.rollback()
            return False

    def convert_trial_to_enrollment(self, request_id: str, user_id: str) -> bool:
        """Convert trial request to student enrollment."""
        # This would integrate with the existing enrollment system
        # For now, just mark as completed
        try:
            query = self.db.query(TrialLessonRequest).filter(TrialLessonRequest.id == request_id)
            if self.school_id:
                query = query.filter(TrialLessonRequest.school_id == self.school_id)
            request = query.first()
            if request:
                request.status = 'completed'
                request.notes = f"Convertido para matrícula por {user_id}"
                self.db.commit()
                return True
            return False
        except Exception:
            self.db.rollback()
            return False

    def close_trial_request(self, request_id: str, notes: Optional[str] = None) -> bool:
        """Close trial request."""
        try:
            query = self.db.query(TrialLessonRequest).filter(TrialLessonRequest.id == request_id)
            if self.school_id:
                query = query.filter(TrialLessonRequest.school_id == self.school_id)
            request = query.first()
            if request:
                request.status = 'cancelled'
                if notes:
                    request.notes = notes
                self.db.commit()
                return True
            return False
        except Exception:
            self.db.rollback()
            return False

    def respond_to_contact_request(self, request_id: str, user_id: str, response: str) -> bool:
        """Respond to contact request."""
        try:
            query = self.db.query(ContactRequest).filter(ContactRequest.id == request_id)
            if self.school_id:
                query = query.filter(ContactRequest.school_id == self.school_id)
            request = query.first()
            if request:
                request.status = 'responded'
                request.response = response
                request.responded_at = datetime.utcnow()
                request.responded_by = user_id
                self.db.commit()
                return True
            return False
        except Exception:
            self.db.rollback()
            return False

    def close_contact_request(self, request_id: str) -> bool:
        """Close contact request."""
        try:
            query = self.db.query(ContactRequest).filter(ContactRequest.id == request_id)
            if self.school_id:
                query = query.filter(ContactRequest.school_id == self.school_id)
            request = query.first()
            if request:
                request.status = 'closed'
                self.db.commit()
                return True
            return False
        except Exception:
            self.db.rollback()
            return False

    def get_leads_stats(self, school_id: Optional[str] = None) -> Dict:
        """Get leads statistics."""
        school_id = school_id or self.school_id

        trial_query = self.db.query(func.count(TrialLessonRequest.id))
        trial_pending_query = self.db.query(func.count(TrialLessonRequest.id)).filter(TrialLessonRequest.status == 'pending')
        trial_contacted_query = self.db.query(func.count(TrialLessonRequest.id)).filter(TrialLessonRequest.status == 'contacted')
        trial_completed_query = self.db.query(func.count(TrialLessonRequest.id)).filter(TrialLessonRequest.status == 'completed')

        contact_query = self.db.query(func.count(ContactRequest.id))
        contact_pending_query = self.db.query(func.count(ContactRequest.id)).filter(ContactRequest.status == 'pending')
        contact_responded_query = self.db.query(func.count(ContactRequest.id)).filter(ContactRequest.status == 'responded')

        if school_id:
            trial_query = trial_query.filter(TrialLessonRequest.school_id == school_id)
            trial_pending_query = trial_pending_query.filter(TrialLessonRequest.school_id == school_id)
            trial_contacted_query = trial_contacted_query.filter(TrialLessonRequest.school_id == school_id)
            trial_completed_query = trial_completed_query.filter(TrialLessonRequest.school_id == school_id)

            contact_query = contact_query.filter(ContactRequest.school_id == school_id)
            contact_pending_query = contact_pending_query.filter(ContactRequest.school_id == school_id)
            contact_responded_query = contact_responded_query.filter(ContactRequest.school_id == school_id)

        trial_total = trial_query.scalar() or 0
        trial_pending = trial_pending_query.scalar() or 0
        trial_contacted = trial_contacted_query.scalar() or 0
        trial_completed = trial_completed_query.scalar() or 0

        contact_total = contact_query.scalar() or 0
        contact_pending = contact_pending_query.scalar() or 0
        contact_responded = contact_responded_query.scalar() or 0

        return {
            'trial_lesson': {
                'total': trial_total,
                'pending': trial_pending,
                'contacted': trial_contacted,
                'completed': trial_completed
            },
            'contact': {
                'total': contact_total,
                'pending': contact_pending,
                'responded': contact_responded
            },
            'total_leads': trial_total + contact_total,
            'conversion_rate': (trial_completed / trial_total * 100) if trial_total > 0 else 0
        }

    def get_portal_analytics(self, days: int = 30, school_id: Optional[str] = None) -> Dict:
        """Get portal analytics for the specified period."""
        school_id = school_id or self.school_id

        start_date = (datetime.utcnow() - timedelta(days=days)).date()
        end_date = datetime.utcnow().date()

        query = self.db.query(PortalAnalytics).filter(
            PortalAnalytics.date >= datetime.combine(start_date, datetime.min.time())
        )
        if school_id:
            query = query.filter(PortalAnalytics.school_id == school_id)

        records = query.order_by(PortalAnalytics.date).all()

        total_page_views = sum(rec.page_views for rec in records)
        total_unique = sum(rec.unique_visitors for rec in records)
        total_trial = sum(rec.trial_requests for rec in records)
        total_contact = sum(rec.contact_requests for rec in records)

        top_pages = [
            {
                "title": "Página inicial",
                "path": "/",
                "views": total_page_views,
            },
            {
                "title": "Cursos",
                "path": "/cursos",
                "views": sum(rec.course_page_views for rec in records),
            },
            {
                "title": "Contato",
                "path": "/contato",
                "views": total_contact,
            },
        ]

        lead_total = total_trial + total_contact
        lead_sources = []
        if lead_total:
            lead_sources = [
                {
                    "name": "Aulas experimentais",
                    "count": total_trial,
                    "percentage": round((total_trial / lead_total) * 100, 1),
                },
                {
                    "name": "Formulário de contato",
                    "count": total_contact,
                    "percentage": round((total_contact / lead_total) * 100, 1),
                },
            ]
        else:
            lead_sources = [
                {"name": "Aulas experimentais", "count": 0, "percentage": 0},
                {"name": "Formulário de contato", "count": 0, "percentage": 0},
            ]

        conversion_funnel = []
        if total_unique:
            trial_rate = round((total_trial / total_unique) * 100, 1)
            contact_rate = round((total_contact / total_unique) * 100, 1)
        else:
            trial_rate = contact_rate = 0
        conversion_funnel = [
            {"name": "Visitantes", "count": total_unique, "rate": 100},
            {"name": "Solicitações de aula", "count": total_trial, "rate": trial_rate},
            {"name": "Formulários de contato", "count": total_contact, "rate": contact_rate},
        ]

        recent_trial = (
            self.db.query(TrialLessonRequest)
            .filter(
                TrialLessonRequest.created_at >= datetime.combine(start_date, datetime.min.time())
            )
        )
        if school_id:
            recent_trial = recent_trial.filter(TrialLessonRequest.school_id == school_id)
        recent_trial = recent_trial.order_by(TrialLessonRequest.created_at.desc()).limit(5).all()

        recent_contact = (
            self.db.query(ContactRequest)
            .filter(
                ContactRequest.created_at >= datetime.combine(start_date, datetime.min.time())
            )
        )
        if school_id:
            recent_contact = recent_contact.filter(ContactRequest.school_id == school_id)
        recent_contact = recent_contact.order_by(ContactRequest.created_at.desc()).limit(5).all()

        recent_leads = [
            {
                "name": lead.name,
                "email": lead.email,
                "phone": lead.phone,
                "source": "trial",
                "status": lead.status,
                "created_at": lead.created_at,
            }
            for lead in recent_trial
        ] + [
            {
                "name": lead.name,
                "email": lead.email,
                "phone": lead.phone,
                "source": "contact",
                "status": lead.status,
                "created_at": lead.created_at,
            }
            for lead in recent_contact
        ]
        recent_leads.sort(key=lambda item: item["created_at"], reverse=True)
        recent_leads = recent_leads[:5]

        summary_metrics = [
            {"label": "Visualizações de página", "value": total_page_views, "change": None},
            {"label": "Visitantes únicos", "value": total_unique, "change": None},
            {"label": "Leads totais", "value": lead_total, "change": None},
            {
                "label": "Taxa de conversão",
                "value": f"{trial_rate:.1f}%" if total_unique else "0%",
                "change": None,
            },
        ]

        return {
            "date_range": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            },
            "summary_metrics": summary_metrics,
            "top_pages": top_pages,
            "lead_sources": lead_sources,
            "conversion_funnel": conversion_funnel,
            "geographic_data": [],
            "recent_leads": recent_leads,
        }

    def _get_default_settings(self) -> PortalSettings:
        """Get default portal settings."""
        return PortalSettings(
            hero_title="🎵 Aprenda Música com os Melhores Professores",
            hero_subtitle="Escola especializada em ensino musical para todas as idades. Transforme sua paixão em habilidade.",
            hero_cta_text="Agende sua Aula Experimental",
            about_content="Somos uma escola dedicada ao ensino musical há mais de 10 anos...",
            contact_email="contato@solmaior.com",
            contact_phone="(11) 99999-9999"
        )
