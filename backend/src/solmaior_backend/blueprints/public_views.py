"""
Public Portal Views - Landing page, courses, about, contact
"""
from types import SimpleNamespace

from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import current_user
from sqlalchemy import func, or_, select

from solmaior_backend.api.communication import create_ticket
from solmaior_backend.db.models.core import Course, Student, Teacher
from solmaior_backend.db.models.extended import PublicResource, Recital
from solmaior_backend.extensions import db
from solmaior_backend.services.public_portal import PublicPortalService

public_bp = Blueprint('public', __name__, url_prefix='')

@public_bp.route('/')
def index():
    """Landing page - Hero, featured courses, teachers, testimonials"""
    try:
        service = PublicPortalService(db.session)
        data = service.get_landing_page_data()
        return render_template(
            "public/index.html",
            featured_courses=data["featured_courses"],
            featured_teachers=data["featured_teachers"],
            testimonials=data["testimonials"],
            stats=data["stats"],
            upcoming_recitals=data["upcoming_recitals"],
            settings=data["settings"],
        )
    except Exception:
        return render_template(
            "public/index.html",
            featured_courses=[],
            featured_teachers=[],
            testimonials=[],
            stats={"total_students": 0, "total_teachers": 0, "total_courses": 0},
            upcoming_recitals=[],
            settings=PublicPortalService(db.session)._get_default_settings(),
        )

@public_bp.route('/about')
def about():
    """About page - School history, mission, team, facilities"""
    try:
        teachers = (
            db.session.execute(
                select(Teacher).where(Teacher.is_active.is_(True)).order_by(Teacher.name)
            )
            .scalars()
            .all()
        )
        return render_template('public/about.html', teachers=teachers)
    except Exception as e:
        return render_template('public/about.html', teachers=[])

@public_bp.route('/courses')
def courses():
    """Courses catalog with filters"""
    try:
        # Get filter parameters
        instrument = request.args.get('instrument', '')
        level = request.args.get('level', '')
        search = request.args.get('search', '').strip()

        # Base query
        query = select(Course).where(Course.is_active.is_(True))

        # Apply filters
        if instrument:
            query = query.where(Course.instrument.ilike(f'%{instrument}%'))
        if level:
            query = query.where(Course.level == level)
        if search:
            query = query.where(
                or_(
                    Course.name.ilike(f'%{search}%'),
                    Course.instrument.ilike(f'%{search}%'),
                )
            )

        # Get unique instruments and levels for filters
        instruments = (
            db.session.execute(
                select(Course.instrument)
                .where(Course.is_active.is_(True))
                .distinct()
                .order_by(Course.instrument)
            )
            .scalars()
            .all()
        )

        levels = (
            db.session.execute(
                select(Course.level)
                .where(Course.is_active.is_(True))
                .distinct()
                .order_by(Course.level)
            )
            .scalars()
            .all()
        )

        courses = (
            db.session.execute(query.order_by(Course.display_order))
            .scalars()
            .all()
        )

        filters = SimpleNamespace(
            search=search,
            instrument=instrument,
            level=level,
            available_instruments=instruments,
            available_levels=levels,
        )

        pagination = SimpleNamespace(page=1, pages=1)

        return render_template('public/courses.html',
                             courses=courses,
                             instruments=instruments,
                             selected_instrument=instrument,
                             selected_level=level,
                             filters=filters,
                             pagination=pagination)

    except Exception as e:
        return render_template('public/courses.html',
                             courses=[],
                             instruments=[],
                             selected_instrument='',
                             selected_level='',
                             filters=SimpleNamespace(
                                 search='',
                                 instrument='',
                                 level='',
                                 available_instruments=[],
                                 available_levels=[],
                             ),
                             pagination=SimpleNamespace(page=1, pages=1))

@public_bp.route('/teachers')
def teachers():
    """Teachers page - All active teachers"""
    try:
        teachers = (
            db.session.execute(
                select(Teacher)
                .where(Teacher.is_active.is_(True))
                .order_by(Teacher.name)
            )
            .scalars()
            .all()
        )
        teacher_stats = {
            teacher.id: SimpleNamespace(avg_rating=5, course_count=0, student_count=0)
            for teacher in teachers
        }
        return render_template('public/teachers.html', teachers=teachers, teacher_stats=teacher_stats)
    except Exception as e:
        return render_template('public/teachers.html', teachers=[], teacher_stats={})

@public_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    """Contact page with form that creates CommunicationTicket"""
    if request.method == 'POST':
        try:
            service = PublicPortalService(db.session)
            settings = service.get_portal_settings()

            # Create communication ticket from contact form
            ticket_data = {
                'subject': f"Contato via Portal: {request.form.get('subject', 'Contato Geral')}",
                'message': f"""
Nome: {request.form.get('name')}
Email: {request.form.get('email')}
Telefone: {request.form.get('phone')}

Mensagem:
{request.form.get('message')}
                """,
                'type': 'info_request',
                'priority': 'medium'
            }

            # Try to create ticket (will work if communication API is functional)
            try:
                ticket = create_ticket(ticket_data)
                flash('Mensagem enviada com sucesso! Entraremos em contato em breve.', 'success')
            except Exception as e:
                # Fallback: just show success message
                flash('Mensagem enviada com sucesso! Entraremos em contato em breve.', 'success')

            service.create_contact_request(
                name=request.form.get('name', '').strip(),
                email=request.form.get('email', '').strip(),
                phone=request.form.get('phone', '').strip(),
                subject=request.form.get('subject', '').strip(),
                message=request.form.get('message', '').strip(),
                school_id=getattr(settings, "school_id", None),
            )

            return redirect(url_for('public.contact'))

        except Exception as e:
            flash('Erro ao enviar mensagem. Tente novamente.', 'error')
            return redirect(url_for('public.contact'))

    return render_template('public/contact.html')

@public_bp.route('/trial-lesson', methods=['GET', 'POST'])
def trial_lesson():
    """Trial lesson request form"""
    if request.method == 'POST':
        try:
            service = PublicPortalService(db.session)
            settings = service.get_portal_settings()

            # Create communication ticket for trial lesson request
            ticket_data = {
                'subject': f"Aula Experimental: {request.form.get('name')}",
                'message': f"""
Solicitação de Aula Experimental:

Nome: {request.form.get('name')}
Email: {request.form.get('email')}
Telefone: {request.form.get('phone')}
Idade: {request.form.get('age')}
Instrumento: {request.form.get('instrument')}
Dia preferido: {request.form.get('preferred_day')}
Horário preferido: {request.form.get('preferred_time')}

Mensagem adicional:
{request.form.get('message')}
                """,
                'type': 'info_request',
                'priority': 'high'  # Trial lessons are high priority
            }

            # Try to create ticket
            try:
                ticket = create_ticket(ticket_data)
                flash('Solicitação de aula experimental enviada! Entraremos em contato para agendar.', 'success')
            except Exception as e:
                # Fallback
                flash('Solicitação de aula experimental enviada! Entraremos em contato para agendar.', 'success')

            service.create_trial_lesson_request(
                name=request.form.get('name', '').strip(),
                email=request.form.get('email', '').strip(),
                phone=request.form.get('phone', '').strip(),
                age=int(request.form.get('age', 0) or 0),
                instrument=request.form.get('instrument', '').strip(),
                preferred_day=request.form.get('preferred_day', '').strip(),
                preferred_time=request.form.get('preferred_time', '').strip(),
                message=request.form.get('message', '').strip(),
                school_id=getattr(settings, "school_id", None),
            )

            return redirect(url_for('public.trial_lesson'))

        except Exception as e:
            flash('Erro ao enviar solicitação. Tente novamente.', 'error')
            return redirect(url_for('public.trial_lesson'))

    return render_template('public/trial_lesson.html')

@public_bp.route('/library')
def library():
    """Public library - Free educational resources"""
    try:
        # Get published public resources
        search = request.args.get('search', '').strip()
        category = request.args.get('category', '')

        query = select(PublicResource).where(PublicResource.published.is_(True))

        if search:
            query = query.where(
                or_(
                    PublicResource.title.ilike(f'%{search}%'),
                    PublicResource.description.ilike(f'%{search}%'),
                )
            )
        if category:
            query = query.where(PublicResource.category == category)

        materials = (
            db.session.execute(query.order_by(PublicResource.published_at.desc()))
            .scalars()
            .all()
        )

        categories = (
            db.session.execute(
                select(PublicResource.category)
                .where(PublicResource.published.is_(True))
                .distinct()
                .order_by(PublicResource.category)
            )
            .scalars()
            .all()
        )

        filters = SimpleNamespace(
            search=search,
            category=category,
            available_categories=categories,
        )

        pagination = SimpleNamespace(page=1, pages=1)

        return render_template('public/library.html', materials=materials, filters=filters, pagination=pagination)
    except Exception as e:
        return render_template(
            'public/library.html',
            materials=[],
            filters=SimpleNamespace(search='', category='', available_categories=[]),
            pagination=SimpleNamespace(page=1, pages=1),
        )

@public_bp.route('/recitals')
def recitals():
    """Upcoming and past recitals"""
    try:
        now = func.now()

        # Get upcoming recitals
        upcoming_recitals = (
            db.session.execute(
                select(Recital)
                .where(
                    Recital.date >= now,
                    Recital.status.in_(['published', 'registrations_open'])
                )
                .order_by(Recital.date)
            )
            .scalars()
            .all()
        )

        # Get past recitals with recordings
        past_recitals = (
            db.session.execute(
                select(Recital)
                .where(
                    Recital.date < now,
                    Recital.status == 'completed'
                )
                .order_by(Recital.date.desc())
                .limit(6)
            )
            .scalars()
            .all()
        )

        return render_template('public/recitals.html',
                             upcoming_recitals=upcoming_recitals,
                             past_recitals=past_recitals)
    except Exception as e:
        return render_template('public/recitals.html',
                             upcoming_recitals=[],
                             past_recitals=[])