from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.pedagogical import LessonService

lessons_views = Blueprint("lessons_views", __name__, url_prefix="/lessons")


@lessons_views.route("/")
@login_required
def list_lessons():
    """List lessons with filters and pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    student_name = request.args.get('student_name')
    teacher_name = request.args.get('teacher_name')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    service = LessonService(db.session)
    result = service.list_lessons(
        school_id=current_user.school_id,
        page=page,
        per_page=per_page,
        status=status,
        student_name=student_name,
        teacher_name=teacher_name,
        date_from=date_from,
        date_to=date_to,
    )

    return render_template(
        "lessons/list.html",
        lessons=result.items,
        pagination=result,
        filters={
            'status': status,
            'student_name': student_name,
            'teacher_name': teacher_name,
            'date_from': date_from,
            'date_to': date_to,
        }
    )


@lessons_views.route("/<lesson_id>/mark-attendance", methods=["POST"])
@login_required
def mark_attendance(lesson_id):
    """Mark attendance for a lesson."""
    service = LessonService(db.session)
    success = service.mark_attendance(lesson_id, current_user.school_id)

    if success:
        flash("Presença marcada com sucesso.", "success")
    else:
        flash("Erro ao marcar presença.", "error")

    return redirect(url_for("lessons_views.list_lessons"))


@lessons_views.route("/<lesson_id>/details")
@login_required
def lesson_details(lesson_id):
    """Show detailed view of a lesson."""
    service = LessonService(db.session)
    lesson = service.get_lesson_details(lesson_id, current_user.school_id)

    if not lesson:
        flash("Aula não encontrada.", "error")
        return redirect(url_for("lessons_views.list_lessons"))

    return render_template("lessons/details.html", lesson=lesson)