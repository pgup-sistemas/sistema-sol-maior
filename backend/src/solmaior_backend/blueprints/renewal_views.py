from __future__ import annotations

from datetime import datetime, date
from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for, jsonify
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.renewal_service import RenewalService

renewal_views = Blueprint("renewal_views", __name__, url_prefix="/renewals")


@renewal_views.route("/")
@login_required
def list_renewals():
    """List renewal requests with filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    student_name = request.args.get('student_name')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    service = RenewalService(db.session)
    renewals, total = service.list_renewals(
        status=status,
        limit=per_page,
        offset=(page - 1) * per_page,
    )

    # Create pagination info
    pagination = {
        'items': renewals,
        'page': page,
        'per_page': per_page,
        'total': total,
        'pages': (total + per_page - 1) // per_page,
    }

    return render_template(
        "renewals/list.html",
        renewals=renewals,
        pagination=pagination,
        filters={
            'status': status,
            'student_name': student_name,
            'date_from': date_from,
            'date_to': date_to,
        }
    )


@renewal_views.route("/<renewal_id>/approve", methods=["POST"])
@login_required
def approve_renewal(renewal_id):
    """Approve renewal request."""
    service = RenewalService(db.session)
    success = service.approve_renewal(renewal_id, current_user.school_id)

    if success:
        flash("Renovação aprovada com sucesso.", "success")
    else:
        flash("Erro ao aprovar renovação.", "error")

    return redirect(url_for("renewal_views.list_renewals"))


# ===== BATCH MANAGEMENT =====

@renewal_views.route("/batches")
@login_required
def list_batches():
    """List renewal batches with filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    renewal_year = request.args.get('renewal_year', type=int)

    service = RenewalService(db.session)
    batches, total = service.list_batches(
        status=status,
        renewal_year=renewal_year,
        limit=per_page,
        offset=(page - 1) * per_page,
    )

    # Create pagination info
    pagination = {
        'items': batches,
        'page': page,
        'per_page': per_page,
        'total': total,
        'pages': (total + per_page - 1) // per_page,
    }

    return render_template(
        "renewals/batches/list.html",
        batches=batches,
        pagination=pagination,
        filters={
            'status': status,
            'renewal_year': renewal_year,
        }
    )


@renewal_views.route("/batches/create", methods=["GET", "POST"])
@login_required
def create_batch():
    """Create a new renewal batch."""
    if request.method == "POST":
        service = RenewalService(db.session)

        try:
            batch = service.create_batch(
                name=request.form.get('name'),
                renewal_year=int(request.form.get('renewal_year')),
                renewal_period=request.form.get('renewal_period'),
                deadline_date=date.fromisoformat(request.form.get('deadline_date')),
                base_discount_percentage=Decimal(request.form.get('base_discount_percentage', '0.00')),
                early_bird_enabled=request.form.get('early_bird_enabled') == 'on',
                reminder_days=int(request.form.get('reminder_days', 7)),
                auto_send_reminders=request.form.get('auto_send_reminders') == 'on',
                description=request.form.get('description'),
                notes=request.form.get('notes'),
            )

            flash(f"Lote '{batch.name}' criado com sucesso.", "success")
            return redirect(url_for("renewal_views.list_batches"))

        except Exception as e:
            flash(f"Erro ao criar lote: {str(e)}", "error")

    return render_template("renewals/batches/create.html")


@renewal_views.route("/batches/<batch_id>")
@login_required
def view_batch(batch_id):
    """View batch details."""
    service = RenewalService(db.session)
    batch = service.get_batch(batch_id)

    # Get renewals for this batch
    renewals, total = service.list_renewals(
        limit=100,  # Show first 100 renewals
        offset=0,
    )

    # Filter renewals for this batch
    batch_renewals = [r for r in renewals if r.batch_id == batch.id]

    return render_template(
        "renewals/batches/view.html",
        batch=batch,
        renewals=batch_renewals,
        total_renewals=len(batch_renewals),
    )


@renewal_views.route("/batches/<batch_id>/process", methods=["POST"])
@login_required
def process_batch(batch_id):
    """Process a batch to send renewal invitations."""
    service = RenewalService(db.session)

    try:
        result = service.process_batch(batch_id)

        flash(
            f"Lote processado com sucesso. "
            f"{result['successful_invitations']} convites enviados para "
            f"{result['processed_students']} alunos.",
            "success"
        )

    except Exception as e:
        flash(f"Erro ao processar lote: {str(e)}", "error")

    return redirect(url_for("renewal_views.view_batch", batch_id=batch_id))


@renewal_views.route("/batches/<batch_id>/status", methods=["POST"])
@login_required
def update_batch_status(batch_id):
    """Update batch status."""
    status = request.form.get('status')
    service = RenewalService(db.session)

    try:
        batch = service.update_batch_status(batch_id, status)
        flash(f"Status do lote atualizado para '{status}'.", "success")

    except Exception as e:
        flash(f"Erro ao atualizar status: {str(e)}", "error")

    return redirect(url_for("renewal_views.view_batch", batch_id=batch_id))


# ===== DISCOUNT TIER MANAGEMENT =====

@renewal_views.route("/discount-tiers")
@login_required
def list_discount_tiers():
    """List discount tiers."""
    service = RenewalService(db.session)
    tiers = service.get_active_discount_tiers()

    return render_template("renewals/discount_tiers/list.html", tiers=tiers)


@renewal_views.route("/discount-tiers/create", methods=["GET", "POST"])
@login_required
def create_discount_tier():
    """Create a new discount tier."""
    if request.method == "POST":
        service = RenewalService(db.session)

        try:
            tier = service.create_discount_tier(
                name=request.form.get('name'),
                discount_percentage=Decimal(request.form.get('discount_percentage')),
                days_before_deadline=int(request.form.get('days_before_deadline')),
                description=request.form.get('description'),
                priority=int(request.form.get('priority', 0)),
            )

            flash(f"Faixa de desconto '{tier.name}' criada com sucesso.", "success")
            return redirect(url_for("renewal_views.list_discount_tiers"))

        except Exception as e:
            flash(f"Erro ao criar faixa de desconto: {str(e)}", "error")

    return render_template("renewals/discount_tiers/create.html")


@renewal_views.route("/discount-tiers/<tier_id>/edit", methods=["GET", "POST"])
@login_required
def edit_discount_tier(tier_id):
    """Edit a discount tier."""
    service = RenewalService(db.session)

    if request.method == "POST":
        try:
            updates = {}
            if 'name' in request.form:
                updates['name'] = request.form.get('name')
            if 'discount_percentage' in request.form:
                updates['discount_percentage'] = Decimal(request.form.get('discount_percentage'))
            if 'days_before_deadline' in request.form:
                updates['days_before_deadline'] = int(request.form.get('days_before_deadline'))
            if 'description' in request.form:
                updates['description'] = request.form.get('description')
            if 'priority' in request.form:
                updates['priority'] = int(request.form.get('priority', 0))
            if 'is_active' in request.form:
                updates['is_active'] = request.form.get('is_active') == 'on'

            tier = service.update_discount_tier(tier_id, **updates)
            flash(f"Faixa de desconto '{tier.name}' atualizada com sucesso.", "success")
            return redirect(url_for("renewal_views.list_discount_tiers"))

        except Exception as e:
            flash(f"Erro ao atualizar faixa de desconto: {str(e)}", "error")

    # For GET request, get the tier
    try:
        # This is a bit hacky since we don't have a get_discount_tier method
        # We'll get all tiers and find the one we want
        tiers = service.get_active_discount_tiers()
        tier = next((t for t in tiers if str(t.id) == tier_id), None)
        if not tier:
            flash("Faixa de desconto não encontrada.", "error")
            return redirect(url_for("renewal_views.list_discount_tiers"))

        return render_template("renewals/discount_tiers/edit.html", tier=tier)

    except Exception as e:
        flash(f"Erro ao carregar faixa de desconto: {str(e)}", "error")
        return redirect(url_for("renewal_views.list_discount_tiers"))


# ===== API ENDPOINTS =====

@renewal_views.route("/api/batches", methods=["GET"])
@login_required
def api_list_batches():
    """API endpoint to list batches."""
    status = request.args.get('status')
    renewal_year = request.args.get('renewal_year', type=int)
    limit = request.args.get('limit', 50, type=int)
    offset = request.args.get('offset', 0, type=int)

    service = RenewalService(db.session)
    batches, total = service.list_batches(
        status=status,
        renewal_year=renewal_year,
        limit=limit,
        offset=offset,
    )

    return jsonify({
        'batches': [{
            'id': str(b.id),
            'name': b.name,
            'status': b.status,
            'renewal_year': b.renewal_year,
            'renewal_period': b.renewal_period,
            'target_students': b.target_students,
            'processed_students': b.processed_students,
            'successful_invitations': b.successful_invitations,
            'failed_invitations': b.failed_invitations,
            'deadline_date': b.deadline_date.isoformat() if b.deadline_date else None,
            'created_at': b.created_at.isoformat() if b.created_at else None,
        } for b in batches],
        'total': total,
        'limit': limit,
        'offset': offset,
    })


@renewal_views.route("/api/discount-tiers", methods=["GET"])
@login_required
def api_list_discount_tiers():
    """API endpoint to list discount tiers."""
    service = RenewalService(db.session)
    tiers = service.get_active_discount_tiers()

    return jsonify({
        'tiers': [{
            'id': str(t.id),
            'name': t.name,
            'description': t.description,
            'discount_percentage': float(t.discount_percentage),
            'days_before_deadline': t.days_before_deadline,
            'priority': t.priority,
            'is_active': t.is_active,
        } for t in tiers]
    })


@renewal_views.route("/api/automated-tasks/process-expired", methods=["POST"])
@login_required
def api_process_expired():
    """API endpoint to process expired renewals."""
    service = RenewalService(db.session)
    expired = service.process_expired_renewals()

    return jsonify({
        'processed': len(expired),
        'expired_renewals': [str(r.id) for r in expired]
    })


@renewal_views.route("/api/automated-tasks/send-reminders", methods=["POST"])
@login_required
def api_send_reminders():
    """API endpoint to send automated reminders."""
    service = RenewalService(db.session)
    result = service.send_automated_reminders()

    return jsonify(result)


@renewal_views.route("/<renewal_id>/reject", methods=["POST"])
@login_required
def reject_renewal(renewal_id):
    """Reject renewal request."""
    reason = request.form.get('reason', 'Rejeitado pelo usuário')
    service = RenewalService(db.session)
    success = service.reject_renewal(renewal_id, reason, current_user.school_id)

    if success:
        flash("Renovação rejeitada.", "success")
    else:
        flash("Erro ao rejeitar renovação.", "error")

    return redirect(url_for("renewal_views.list_renewals"))


@renewal_views.route("/bulk-create", methods=["POST"])
@login_required
def bulk_create_renewals():
    """Create renewal requests in bulk."""
    service = RenewalService(db.session)
    renewal_year = datetime.now().year + 1
    renewal_period = "annual"
    renewals = service.generate_batch_renewals(renewal_year, renewal_period)
    count = len(renewals)

    if count > 0:
        flash(f"{count} solicitações de renovação criadas com sucesso.", "success")
    else:
        flash("Nenhum aluno ativo encontrado para renovação.", "info")

    return redirect(url_for("renewal_views.list_renewals"))