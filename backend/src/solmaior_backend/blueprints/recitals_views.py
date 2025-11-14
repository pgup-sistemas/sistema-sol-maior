from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.recital_service import RecitalService

recitals_views = Blueprint("recitals_views", __name__, url_prefix="/recitals")


@recitals_views.route("/")
@login_required
def list_recitals():
    """List recitals with filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    service = RecitalService(db.session)
    result = service.list_recitals(
        school_id=current_user.school_id,
        page=page,
        per_page=per_page,
        status=status,
        date_from=date_from,
        date_to=date_to,
    )

    return render_template(
        "recitals/list.html",
        recitals=result.items,
        pagination=result,
        filters={
            'status': status,
            'date_from': date_from,
            'date_to': date_to,
        }
    )


@recitals_views.route("/<recital_id>/participants")
@login_required
def manage_participants(recital_id):
    """Manage participants for a recital."""
    service = RecitalService(db.session)
    recital = service.get_recital_details(recital_id, current_user.school_id)

    if not recital:
        flash("Recital não encontrado.", "error")
        return redirect(url_for("recitals_views.list_recitals"))

    participants = service.get_participants(recital_id)

    return render_template(
        "recitals/participants.html",
        recital=recital,
        participants=participants
    )


@recitals_views.route("/<recital_id>/add-participant", methods=["POST"])
@login_required
def add_participant(recital_id):
    """Add participant to recital."""
    student_id = request.form.get('student_id')

    service = RecitalService(db.session)
    success = service.add_participant(recital_id, student_id, current_user.school_id)

    if success:
        flash("Participante adicionado com sucesso.", "success")
    else:
        flash("Erro ao adicionar participante.", "error")

    return redirect(url_for("recitals_views.manage_participants", recital_id=recital_id))


@recitals_views.route("/<recital_id>/remove-participant/<participant_id>", methods=["POST"])
@login_required
def remove_participant(recital_id, participant_id):
    """Remove participant from recital."""
    service = RecitalService(db.session)
    success = service.remove_participant(participant_id, current_user.school_id)

    if success:
        flash("Participante removido com sucesso.", "success")
    else:
        flash("Erro ao remover participante.", "error")

    return redirect(url_for("recitals_views.manage_participants", recital_id=recital_id))