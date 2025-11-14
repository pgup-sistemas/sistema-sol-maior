from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.subscription_service import SubscriptionService
from solmaior_backend.services.invoice_service import InvoiceService
from solmaior_backend.services.pedagogical import LessonService

student_portal = Blueprint("student_portal", __name__, url_prefix="/portal")


@student_portal.route("/")
@login_required
def dashboard():
    """Student/Guardian portal dashboard."""
    if current_user.role not in ['student', 'guardian']:
        flash("Acesso negado.", "error")
        return redirect(url_for("dashboard_views.index"))

    # Get student data based on user role
    if current_user.role == 'student':
        student_id = current_user.student.id if hasattr(current_user, 'student') else None
    else:  # guardian
        # For guardians, we'll need to select a student or show all children
        # For now, get the first child
        from solmaior_backend.db.models.core import StudentGuardian
        student_guardian = db.session.query(StudentGuardian).filter(
            StudentGuardian.guardian_id == current_user.guardian.id
        ).first()
        student_id = student_guardian.student_id if student_guardian else None

    if not student_id:
        return render_template("student_portal/select_student.html")

    # Get student subscriptions
    subscription_service = SubscriptionService(db.session)
    subscriptions = subscription_service.get_student_subscriptions(student_id)

    # Get recent payments
    payments = subscription_service.get_student_payments(student_id, limit=5)

    # Get upcoming lessons
    lesson_service = LessonService(db.session)
    upcoming_lessons = lesson_service.get_student_upcoming_lessons(student_id, limit=5)

    # Get recent feedback
    recent_feedback = lesson_service.get_student_recent_feedback(student_id, limit=3)

    return render_template(
        "student_portal/dashboard.html",
        subscriptions=subscriptions,
        payments=payments,
        upcoming_lessons=upcoming_lessons,
        recent_feedback=recent_feedback
    )


@student_portal.route("/lessons")
@login_required
def lessons():
    """Student lesson schedule."""
    if current_user.role not in ['student', 'guardian']:
        flash("Acesso negado.", "error")
        return redirect(url_for("dashboard_views.index"))

    # Get student ID (similar logic as dashboard)
    if current_user.role == 'student':
        student_id = current_user.student.id if hasattr(current_user, 'student') else None
    else:  # guardian
        from solmaior_backend.db.models.core import StudentGuardian
        student_guardian = db.session.query(StudentGuardian).filter(
            StudentGuardian.guardian_id == current_user.guardian.id
        ).first()
        student_id = student_guardian.student_id if student_guardian else None

    if not student_id:
        return render_template("student_portal/select_student.html")

    lesson_service = LessonService(db.session)
    upcoming_lessons = lesson_service.get_student_upcoming_lessons(student_id)
    past_lessons = lesson_service.get_student_past_lessons(student_id, limit=10)

    return render_template(
        "student_portal/lessons.html",
        upcoming_lessons=upcoming_lessons,
        past_lessons=past_lessons
    )


@student_portal.route("/payments")
@login_required
def payments():
    """Student payment history."""
    if current_user.role not in ['student', 'guardian']:
        flash("Acesso negado.", "error")
        return redirect(url_for("dashboard_views.index"))

    # Get student ID
    if current_user.role == 'student':
        student_id = current_user.student.id if hasattr(current_user, 'student') else None
    else:  # guardian
        from solmaior_backend.db.models.core import StudentGuardian
        student_guardian = db.session.query(StudentGuardian).filter(
            StudentGuardian.guardian_id == current_user.guardian.id
        ).first()
        student_id = student_guardian.student_id if student_guardian else None

    if not student_id:
        return render_template("student_portal/select_student.html")

    subscription_service = SubscriptionService(db.session)
    payments = subscription_service.get_student_payments(student_id)

    return render_template("student_portal/payments.html", payments=payments)


@student_portal.route("/feedback")
@login_required
def feedback():
    """Student feedback history."""
    if current_user.role not in ['student', 'guardian']:
        flash("Acesso negado.", "error")
        return redirect(url_for("dashboard_views.index"))

    # Get student ID
    if current_user.role == 'student':
        student_id = current_user.student.id if hasattr(current_user, 'student') else None
    else:  # guardian
        from solmaior_backend.db.models.core import StudentGuardian
        student_guardian = db.session.query(StudentGuardian).filter(
            StudentGuardian.guardian_id == current_user.guardian.id
        ).first()
        student_id = student_guardian.student_id if student_guardian else None

    if not student_id:
        return render_template("student_portal/select_student.html")

    lesson_service = LessonService(db.session)
    feedback_list = lesson_service.get_student_feedback(student_id)

    return render_template("student_portal/feedback.html", feedback=feedback_list)


@student_portal.route("/materials")
@login_required
def materials():
    """Student educational materials."""
    if current_user.role not in ['student', 'guardian']:
        flash("Acesso negado.", "error")
        return redirect(url_for("dashboard_views.index"))

    # Get student ID
    if current_user.role == 'student':
        student_id = current_user.student.id if hasattr(current_user, 'student') else None
    else:  # guardian
        from solmaior_backend.db.models.core import StudentGuardian
        student_guardian = db.session.query(StudentGuardian).filter(
            StudentGuardian.guardian_id == current_user.guardian.id
        ).first()
        student_id = student_guardian.student_id if student_guardian else None

    if not student_id:
        return render_template("student_portal/select_student.html")

    from solmaior_backend.services.educational_material_service import EducationalMaterialService
    material_service = EducationalMaterialService(db.session)
    materials = material_service.get_student_materials(student_id)

    return render_template("student_portal/materials.html", materials=materials)


@student_portal.route("/profile")
@login_required
def profile():
    """Student profile management."""
    if current_user.role not in ['student', 'guardian']:
        flash("Acesso negado.", "error")
        return redirect(url_for("dashboard_views.index"))

    return render_template("student_portal/profile.html", user=current_user)


@student_portal.route("/reschedule/<lesson_id>", methods=["GET", "POST"])
@login_required
def request_reschedule(lesson_id):
    """Request lesson reschedule."""
    if current_user.role not in ['student', 'guardian']:
        flash("Acesso negado.", "error")
        return redirect(url_for("student_portal.lessons"))

    if request.method == "POST":
        reason = request.form.get('reason')
        preferred_date = request.form.get('preferred_date')
        preferred_time = request.form.get('preferred_time')

        from solmaior_backend.services.reschedule_service import RescheduleService
        reschedule_service = RescheduleService(db.session)

        success = reschedule_service.create_reschedule_request(
            lesson_id=lesson_id,
            requested_by_id=current_user.id,
            justification=reason,
            new_date=preferred_date,
            new_start_time=preferred_time
        )

        if success:
            flash("Solicitação de remarcação enviada com sucesso.", "success")
        else:
            flash("Erro ao enviar solicitação.", "error")

        return redirect(url_for("student_portal.lessons"))

    # Get lesson details for the form
    lesson_service = LessonService(db.session)
    lesson = lesson_service.get_lesson_details(lesson_id, current_user.school_id)

    return render_template("student_portal/reschedule.html", lesson=lesson)


@student_portal.route("/calendar")
@login_required
def calendar():
    """Student calendar view."""
    if current_user.role not in ['student', 'guardian']:
        flash("Acesso negado.", "error")
        return redirect(url_for("dashboard_views.index"))

    # Get student ID
    if current_user.role == 'student':
        student_id = current_user.student.id if hasattr(current_user, 'student') else None
    else:  # guardian
        from solmaior_backend.db.models.core import StudentGuardian
        student_guardian = db.session.query(StudentGuardian).filter(
            StudentGuardian.guardian_id == current_user.guardian.id
        ).first()
        student_id = student_guardian.student_id if student_guardian else None

    if not student_id:
        return render_template("student_portal/select_student.html")

    return render_template(
        "student_portal/calendar.html",
        student_id=student_id,
        use_calendar=True
    )