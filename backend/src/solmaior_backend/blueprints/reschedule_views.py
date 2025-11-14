"""Views for lesson reschedule management."""

from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user

from solmaior_backend.services.reschedule_service import RescheduleService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

reschedule_bp = Blueprint("reschedule", __name__, url_prefix="/reschedule")


@reschedule_bp.route("/")
@login_required
def index():
    """List reschedule requests."""
    service = RescheduleService()

    try:
        # Get filter parameters
        approval_status = request.args.get("status")
        initiated_by = request.args.get("initiated_by")
        page = int(request.args.get("page", 1))
        per_page = 20

        reschedules, total = service.list_reschedules(
            approval_status=approval_status,
            initiated_by=initiated_by,
            limit=per_page,
            offset=(page - 1) * per_page,
        )

        return render_template(
            "reschedule/index.html",
            reschedules=reschedules,
            total=total,
            page=page,
            per_page=per_page,
            approval_status=approval_status,
            initiated_by=initiated_by,
        )
    except Exception as e:
        flash(f"Erro ao carregar reagendamentos: {str(e)}", "error")
        return render_template("reschedule/index.html", reschedules=[], total=0, page=1, per_page=20)


@reschedule_bp.route("/request/<lesson_id>", methods=["GET", "POST"])
@login_required
def request_reschedule(lesson_id):
    """Request a reschedule for a lesson."""
    service = RescheduleService()

    try:
        if request.method == "POST":
            # Create reschedule request
            data = request.form

            reschedule = service.create_reschedule_request(
                original_lesson_id=lesson_id,
                requested_by_id=current_user.id,
                initiated_by=data.get("initiated_by", "student"),
                justification=data.get("justification"),
                new_date=data.get("new_date") or None,
                new_start_time=data.get("new_start_time") or None,
                new_end_time=data.get("new_end_time") or None,
                new_room_id=data.get("new_room_id") or None,
            )

            flash("Solicitação de reagendamento criada com sucesso!", "success")
            return redirect(url_for("reschedule.view_reschedule", reschedule_id=reschedule.id))

        # GET request - show form
        return render_template("reschedule/request.html", lesson_id=lesson_id)

    except ValidationError as e:
        flash(f"Erro de validação: {str(e)}", "error")
        return render_template("reschedule/request.html", lesson_id=lesson_id)
    except Exception as e:
        flash(f"Erro ao criar solicitação: {str(e)}", "error")
        return render_template("reschedule/request.html", lesson_id=lesson_id)


@reschedule_bp.route("/<reschedule_id>")
@login_required
def view_reschedule(reschedule_id):
    """View a reschedule request."""
    service = RescheduleService()

    try:
        reschedule = service.get_reschedule(reschedule_id)
        return render_template("reschedule/view.html", reschedule=reschedule)
    except NotFoundError:
        flash("Solicitação de reagendamento não encontrada.", "error")
        return redirect(url_for("reschedule.index"))
    except Exception as e:
        flash(f"Erro ao carregar solicitação: {str(e)}", "error")
        return redirect(url_for("reschedule.index"))


@reschedule_bp.route("/<reschedule_id>/approve", methods=["POST"])
@login_required
def approve_reschedule(reschedule_id):
    """Approve a reschedule request."""
    service = RescheduleService()

    try:
        data = request.form

        reschedule = service.approve_reschedule(
            reschedule_id=reschedule_id,
            approved_by_id=current_user.id,
            create_new_lesson=data.get("create_new_lesson", "true").lower() == "true",
            override_date=data.get("override_date") or None,
            override_start_time=data.get("override_start_time") or None,
            override_end_time=data.get("override_end_time") or None,
            override_room_id=data.get("override_room_id") or None,
            notes=data.get("notes"),
        )

        flash("Solicitação de reagendamento aprovada com sucesso!", "success")
        return redirect(url_for("reschedule.view_reschedule", reschedule_id=reschedule_id))

    except ValidationError as e:
        flash(f"Erro de validação: {str(e)}", "error")
    except NotFoundError:
        flash("Solicitação de reagendamento não encontrada.", "error")
    except Exception as e:
        flash(f"Erro ao aprovar solicitação: {str(e)}", "error")

    return redirect(url_for("reschedule.view_reschedule", reschedule_id=reschedule_id))


@reschedule_bp.route("/<reschedule_id>/decline", methods=["POST"])
@login_required
def decline_reschedule(reschedule_id):
    """Decline a reschedule request."""
    service = RescheduleService()

    try:
        data = request.form

        reschedule = service.decline_reschedule(
            reschedule_id=reschedule_id,
            declined_by_id=current_user.id,
            reason_for_decline=data.get("reason_for_decline"),
            offer_alternatives=None,  # Could be enhanced later
        )

        flash("Solicitação de reagendamento rejeitada.", "info")
        return redirect(url_for("reschedule.view_reschedule", reschedule_id=reschedule_id))

    except ValidationError as e:
        flash(f"Erro de validação: {str(e)}", "error")
    except NotFoundError:
        flash("Solicitação de reagendamento não encontrada.", "error")
    except Exception as e:
        flash(f"Erro ao rejeitar solicitação: {str(e)}", "error")

    return redirect(url_for("reschedule.view_reschedule", reschedule_id=reschedule_id))


@reschedule_bp.route("/<reschedule_id>/edit", methods=["GET", "POST"])
@login_required
def edit_reschedule(reschedule_id):
    """Edit a pending reschedule request."""
    service = RescheduleService()

    try:
        reschedule = service.get_reschedule(reschedule_id)

        if reschedule.approval_status != "pending":
            flash("Não é possível editar uma solicitação que não está pendente.", "error")
            return redirect(url_for("reschedule.view_reschedule", reschedule_id=reschedule_id))

        if request.method == "POST":
            data = request.form
            updates = {}

            if data.get("justification"):
                updates["justification"] = data.get("justification")
            if data.get("new_date"):
                updates["new_date"] = data.get("new_date")
            if data.get("new_start_time"):
                updates["new_start_time"] = data.get("new_start_time")
            if data.get("new_end_time"):
                updates["new_end_time"] = data.get("new_end_time")
            if data.get("new_room_id"):
                updates["new_room_id"] = data.get("new_room_id")

            if updates:
                reschedule = service.update_reschedule(reschedule_id, **updates)
                flash("Solicitação atualizada com sucesso!", "success")
                return redirect(url_for("reschedule.view_reschedule", reschedule_id=reschedule_id))

        return render_template("reschedule/edit.html", reschedule=reschedule)

    except ValidationError as e:
        flash(f"Erro de validação: {str(e)}", "error")
    except NotFoundError:
        flash("Solicitação de reagendamento não encontrada.", "error")
        return redirect(url_for("reschedule.index"))
    except Exception as e:
        flash(f"Erro ao editar solicitação: {str(e)}", "error")

    return redirect(url_for("reschedule.view_reschedule", reschedule_id=reschedule_id))


# AJAX endpoints for conflict checking and suggestions
@reschedule_bp.route("/api/<lesson_id>/check-conflicts", methods=["POST"])
@login_required
def api_check_conflicts(lesson_id):
    """API endpoint to check for reschedule conflicts."""
    service = RescheduleService()

    try:
        data = request.get_json()

        conflicts = service.check_reschedule_conflicts(
            original_lesson_id=lesson_id,
            new_date=data.get("new_date"),
            new_start_time=data.get("new_start_time"),
            new_end_time=data.get("new_end_time"),
            new_room_id=data.get("new_room_id"),
        )

        return jsonify({
            "success": True,
            "conflicts": conflicts
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@reschedule_bp.route("/api/<lesson_id>/suggest-alternatives", methods=["POST"])
@login_required
def api_suggest_alternatives(lesson_id):
    """API endpoint to get alternative time suggestions."""
    service = RescheduleService()

    try:
        data = request.get_json()

        suggestions = service.suggest_alternative_times(
            original_lesson_id=lesson_id,
            preferred_date=data.get("preferred_date"),
            days_ahead=data.get("days_ahead", 7),
            max_suggestions=data.get("max_suggestions", 5),
        )

        return jsonify({
            "success": True,
            "suggestions": suggestions
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500