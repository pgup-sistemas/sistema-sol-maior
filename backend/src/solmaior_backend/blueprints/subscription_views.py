from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.subscription_service import SubscriptionService

subscription_views = Blueprint("subscription_views", __name__, url_prefix="/subscriptions")


@subscription_views.route("/")
@login_required
def list_subscriptions():
    """List subscriptions with advanced filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)

    # Basic filters
    status = request.args.get('status')
    student_name = request.args.get('student_name')
    plan_type = request.args.get('plan_type')

    # Advanced filters
    start_date_from = request.args.get('start_date_from')
    start_date_to = request.args.get('start_date_to')
    next_billing_from = request.args.get('next_billing_from')
    next_billing_to = request.args.get('next_billing_to')
    amount_min = request.args.get('amount_min', type=float)
    amount_max = request.args.get('amount_max', type=float)

    # Parse dates
    from datetime import datetime
    start_date_from_parsed = None
    start_date_to_parsed = None
    next_billing_from_parsed = None
    next_billing_to_parsed = None

    if start_date_from:
        try:
            start_date_from_parsed = datetime.strptime(start_date_from, '%Y-%m-%d').date()
        except ValueError:
            pass
    if start_date_to:
        try:
            start_date_to_parsed = datetime.strptime(start_date_to, '%Y-%m-%d').date()
        except ValueError:
            pass
    if next_billing_from:
        try:
            next_billing_from_parsed = datetime.strptime(next_billing_from, '%Y-%m-%d').date()
        except ValueError:
            pass
    if next_billing_to:
        try:
            next_billing_to_parsed = datetime.strptime(next_billing_to, '%Y-%m-%d').date()
        except ValueError:
            pass

    service = SubscriptionService(db.session)
    subscriptions, total = service.list_subscriptions(
        status=status,
        student_name=student_name,
        plan_type=plan_type,
        start_date_from=start_date_from_parsed,
        start_date_to=start_date_to_parsed,
        next_billing_from=next_billing_from_parsed,
        next_billing_to=next_billing_to_parsed,
        amount_min=amount_min,
        amount_max=amount_max,
        limit=per_page,
        offset=(page - 1) * per_page,
    )

    # Create pagination info
    pagination = {
        'items': subscriptions,
        'page': page,
        'per_page': per_page,
        'total': total,
        'pages': (total + per_page - 1) // per_page,
        'has_prev': page > 1,
        'has_next': page < ((total + per_page - 1) // per_page),
        'prev_num': page - 1 if page > 1 else None,
        'next_num': page + 1 if page < ((total + per_page - 1) // per_page) else None,
    }

    return render_template(
        "subscriptions/list.html",
        subscriptions=subscriptions,
        pagination=pagination,
        filters={
            'status': status,
            'student_name': student_name,
            'plan_type': plan_type,
            'start_date_from': start_date_from,
            'start_date_to': start_date_to,
            'next_billing_from': next_billing_from,
            'next_billing_to': next_billing_to,
            'amount_min': amount_min,
            'amount_max': amount_max,
        }
    )


@subscription_views.route("/<subscription_id>")
@login_required
def subscription_detail(subscription_id):
    """Show subscription details with payment timeline."""
    service = SubscriptionService(db.session)
    subscription = service.get_subscription(subscription_id)

    if not subscription:
        flash("Assinatura não encontrada.", "error")
        return redirect(url_for("subscription_views.list_subscriptions"))

    payments = service.get_subscription_payments(subscription_id)

    return render_template(
        "subscriptions/detail.html",
        subscription=subscription,
        payments=payments,
    )


@subscription_views.route("/<subscription_id>/activate", methods=["POST"])
@login_required
def activate_subscription(subscription_id):
    """Activate a subscription."""
    service = SubscriptionService(db.session)
    success = service.activate_subscription(subscription_id)

    if success:
        flash("Assinatura ativada com sucesso.", "success")
    else:
        flash("Erro ao ativar assinatura.", "error")

    return redirect(url_for("subscription_views.subscription_detail", subscription_id=subscription_id))


@subscription_views.route("/<subscription_id>/suspend", methods=["POST"])
@login_required
def suspend_subscription(subscription_id):
    """Suspend a subscription."""
    reason = request.form.get('reason', 'Suspenso pelo usuário')
    service = SubscriptionService(db.session)
    success = service.suspend_subscription(subscription_id, reason)

    if success:
        flash("Assinatura suspensa com sucesso.", "success")
    else:
        flash("Erro ao suspender assinatura.", "error")

    return redirect(url_for("subscription_views.subscription_detail", subscription_id=subscription_id))


@subscription_views.route("/<subscription_id>/cancel", methods=["POST"])
@login_required
def cancel_subscription(subscription_id):
    """Cancel a subscription."""
    reason = request.form.get('reason', 'Cancelado pelo usuário')
    immediate = request.form.get('immediate', 'false').lower() == 'true'

    service = SubscriptionService(db.session)
    success = service.cancel_subscription(subscription_id, reason, immediate)

    if success:
        flash("Assinatura cancelada com sucesso.", "success")
    else:
        flash("Erro ao cancelar assinatura.", "error")

    return redirect(url_for("subscription_views.subscription_detail", subscription_id=subscription_id))


@subscription_views.route("/bulk-activate", methods=["POST"])
@login_required
def bulk_activate_subscriptions():
    """Bulk activate multiple subscriptions."""
    subscription_ids = request.form.getlist('subscription_ids[]')
    if not subscription_ids:
        flash("Nenhuma assinatura selecionada.", "error")
        return redirect(url_for("subscription_views.list_subscriptions"))

    try:
        uuid_ids = [UUID(id.strip()) for id in subscription_ids if id.strip()]
        service = SubscriptionService(db.session)
        result = service.bulk_activate_subscriptions(uuid_ids)

        success_count = len(result["successful"])
        failed_count = len(result["failed"])

        if success_count > 0:
            flash(f"{success_count} assinatura(s) ativada(s) com sucesso.", "success")
        if failed_count > 0:
            flash(f"{failed_count} assinatura(s) não puderam ser ativadas.", "warning")

    except ValueError as e:
        flash("IDs de assinatura inválidos.", "error")

    return redirect(url_for("subscription_views.list_subscriptions"))


@subscription_views.route("/bulk-suspend", methods=["POST"])
@login_required
def bulk_suspend_subscriptions():
    """Bulk suspend multiple subscriptions."""
    subscription_ids = request.form.getlist('subscription_ids[]')
    reason = request.form.get('reason', 'Suspenso em lote')

    if not subscription_ids:
        flash("Nenhuma assinatura selecionada.", "error")
        return redirect(url_for("subscription_views.list_subscriptions"))

    try:
        uuid_ids = [UUID(id.strip()) for id in subscription_ids if id.strip()]
        service = SubscriptionService(db.session)
        result = service.bulk_suspend_subscriptions(uuid_ids, reason)

        success_count = len(result["successful"])
        failed_count = len(result["failed"])

        if success_count > 0:
            flash(f"{success_count} assinatura(s) suspensa(s) com sucesso.", "success")
        if failed_count > 0:
            flash(f"{failed_count} assinatura(s) não puderam ser suspensas.", "warning")

    except ValueError as e:
        flash("IDs de assinatura inválidos.", "error")

    return redirect(url_for("subscription_views.list_subscriptions"))


@subscription_views.route("/bulk-cancel", methods=["POST"])
@login_required
def bulk_cancel_subscriptions():
    """Bulk cancel multiple subscriptions."""
    subscription_ids = request.form.getlist('subscription_ids[]')
    reason = request.form.get('reason', 'Cancelado em lote')
    immediate = request.form.get('immediate', 'false').lower() == 'true'

    if not subscription_ids:
        flash("Nenhuma assinatura selecionada.", "error")
        return redirect(url_for("subscription_views.list_subscriptions"))

    try:
        uuid_ids = [UUID(id.strip()) for id in subscription_ids if id.strip()]
        service = SubscriptionService(db.session)
        result = service.bulk_cancel_subscriptions(uuid_ids, reason, immediate)

        success_count = len(result["successful"])
        failed_count = len(result["failed"])

        if success_count > 0:
            flash(f"{success_count} assinatura(s) cancelada(s) com sucesso.", "success")
        if failed_count > 0:
            flash(f"{failed_count} assinatura(s) não puderam ser canceladas.", "warning")

    except ValueError as e:
        flash("IDs de assinatura inválidos.", "error")

    return redirect(url_for("subscription_views.list_subscriptions"))


@subscription_views.route("/bulk-generate-payments", methods=["POST"])
@login_required
def bulk_generate_payments():
    """Bulk generate payments for multiple subscriptions."""
    subscription_ids = request.form.getlist('subscription_ids[]')

    if not subscription_ids:
        flash("Nenhuma assinatura selecionada.", "error")
        return redirect(url_for("subscription_views.list_subscriptions"))

    try:
        uuid_ids = [UUID(id.strip()) for id in subscription_ids if id.strip()]
        service = SubscriptionService(db.session)
        result = service.bulk_generate_payments(uuid_ids)

        success_count = len(result["successful"])
        failed_count = len(result["failed"])

        if success_count > 0:
            flash(f"Pagamentos gerados para {success_count} assinatura(s).", "success")
        if failed_count > 0:
            flash(f"Não foi possível gerar pagamentos para {failed_count} assinatura(s).", "warning")

    except ValueError as e:
        flash("IDs de assinatura inválidos.", "error")

    return redirect(url_for("subscription_views.list_subscriptions"))