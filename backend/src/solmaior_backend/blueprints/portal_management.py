from __future__ import annotations

from types import SimpleNamespace
import uuid

from flask import Blueprint, flash, redirect, render_template, request, url_for, jsonify
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.core import context
from solmaior_backend.services.public_portal import PublicPortalService
from solmaior_backend.services.uploads import FileUploadService
from solmaior_backend.db.models.extended import (
    PublicBanner,
    PublicCourseHighlight,
    PublicContentStatus,
    Testimonial,
)
from solmaior_backend.db.models.core import Course

portal_management = Blueprint("portal_management", __name__, url_prefix="/portal")


def _parse_uuid(value: str | None) -> uuid.UUID | None:
    if not value:
        return None
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


def _check_portal_access() -> bool:
    """Check if current user has access to portal management."""
    try:
        if not current_user or not hasattr(current_user, "is_authenticated"):
            return False
        if not current_user.is_authenticated:
            return False
        # Get role - handle both Enum and string types
        role_value = getattr(current_user, "role", None)
        if role_value is None:
            return False
        # Convert to string (handles Enum.value or direct string)
        if hasattr(role_value, "value"):
            user_role = str(role_value.value).lower().strip()
        else:
            user_role = str(role_value).lower().strip()
        return user_role in ["admin", "secretary"]
    except Exception:
        # If any error occurs, deny access
        return False


@portal_management.route("/", methods=["GET", "POST"])
@login_required
def portal():
    """Portal settings dashboard for landing page management."""
    # Debug: Check user and role
    if not _check_portal_access():
        # Get role for better error message
        role_value = getattr(current_user, "role", None)
        if role_value:
            if hasattr(role_value, "value"):
                role_str = str(role_value.value)
            else:
                role_str = str(role_value)
        else:
            role_str = "não definido"
        flash(
            f"Acesso negado. Apenas administradores e secretários podem acessar esta página. "
            f"Seu perfil atual: {role_str}",
            "error",
        )
        return redirect(url_for("dashboard_views.index"))

    raw_school_id = getattr(current_user, "school_id", None)
    school_id = str(raw_school_id) if raw_school_id else None
    if not school_id:
        flash(
            "Seu usuário não possui escola associada. Exibindo configurações padrão; associe uma escola para habilitar as alterações.",
            "warning",
        )

    service = PublicPortalService(db.session, school_id=school_id)

    if request.method == "POST":
        if not school_id:
            flash("Associe sua conta a uma escola antes de salvar as configurações do portal.", "error")
            return redirect(url_for("portal_management.portal"))

        success = service.update_portal_settings(
            request.form.get("hero_title", ""),
            request.form.get("hero_subtitle", ""),
            request.form.get("hero_cta_text", ""),
            request.form.get("about_content", ""),
            request.form.get("contact_email", ""),
            request.form.get("contact_phone", ""),
            school_id=school_id,
        )

        if success:
            flash("Configurações do portal atualizadas com sucesso.", "success")
        else:
            flash("Erro ao atualizar as configurações do portal.", "error")

        return redirect(url_for("portal_management.portal"))

    settings = service.get_portal_settings(school_id=school_id)
    stats = SimpleNamespace(**service.get_portal_stats())

    return render_template("admin/portal.html", settings=settings, stats=stats)


@portal_management.route("/content/banners", methods=["GET", "POST"])
@login_required
def manage_banners():
    """Manage landing page banners."""
    if not _check_portal_access():
        flash("Acesso negado. Apenas administradores e secretários podem acessar esta página.", "error")
        return redirect(url_for("dashboard_views.index"))

    school_uuid = _parse_uuid(getattr(current_user, "school_id", None))
    if not school_uuid:
        flash("Seu usuário não possui escola associada. Entre em contato com o suporte.", "error")
        return redirect(url_for("portal_management.portal"))

    if request.method == "POST":
        action = request.form.get("action", "").lower()
        banner_id = _parse_uuid(request.form.get("banner_id"))

        try:
            if action == "create":
                status = PublicContentStatus(request.form.get("status", PublicContentStatus.DRAFT.value))
                banner = PublicBanner(
                    school_id=school_uuid,
                    title=request.form.get("title", "").strip(),
                    subtitle=request.form.get("subtitle", "").strip(),
                    cta_text=request.form.get("cta_text", "").strip(),
                    cta_url=request.form.get("cta_url", "").strip() or None,
                    status=status,
                    created_by_id=current_user.id,
                    updated_by_id=current_user.id,
                )
                db.session.add(banner)
                db.session.commit()
                flash("Banner criado com sucesso.", "success")

            elif action in {"update", "upload"} and banner_id:
                banner = (
                    db.session.query(PublicBanner)
                    .filter(PublicBanner.id == banner_id, PublicBanner.school_id == school_uuid)
                    .first()
                )
                if not banner:
                    flash("Banner não encontrado.", "error")
                else:
                    file_storage = request.files.get("file") if request.files else None
                    if file_storage and file_storage.filename:
                        previous_school = context.get_school_id()
                        previous_tenant = context.get_tenant_code()
                        tenant_code = getattr(getattr(current_user, "school", None), "tenant_code", None)
                        context.set_school_context(str(school_uuid), tenant_code)
                        try:
                            upload = FileUploadService(db.session).upload_file(
                                file_storage,
                                uploaded_by=current_user.id,
                                entity_type="public_banner",
                                entity_id=banner.id,
                                is_public=True,
                                file_type="image",
                            )
                            banner.background_image_id = upload.id
                        finally:
                            context.set_school_context(previous_school, previous_tenant)
                    elif action == "upload":
                        flash("Selecione um arquivo válido para upload.", "error")

                    banner.title = request.form.get("title", "").strip()
                    banner.subtitle = request.form.get("subtitle", "").strip()
                    banner.cta_text = request.form.get("cta_text", "").strip()
                    banner.cta_url = request.form.get("cta_url", "").strip() or None
                    banner.status = PublicContentStatus(
                        request.form.get("status", banner.status.value)
                    )
                    banner.updated_by_id = current_user.id
                    db.session.commit()
                    flash(
                        "Imagem do banner atualizada com sucesso."
                        if action == "upload" and file_storage and file_storage.filename
                        else "Banner atualizado com sucesso.",
                        "success",
                    )

            elif action == "delete" and banner_id:
                banner = (
                    db.session.query(PublicBanner)
                    .filter(PublicBanner.id == banner_id, PublicBanner.school_id == school_uuid)
                    .first()
                )
                if banner:
                    db.session.delete(banner)
                    db.session.commit()
                    flash("Banner excluído.", "success")
                else:
                    flash("Banner não encontrado.", "error")

            elif action == "publish" and banner_id:
                banner = (
                    db.session.query(PublicBanner)
                    .filter(PublicBanner.id == banner_id, PublicBanner.school_id == school_uuid)
                    .first()
                )
                if banner:
                    banner.status = PublicContentStatus.PUBLISHED
                    banner.updated_by_id = current_user.id
                    db.session.commit()
                    flash("Banner publicado.", "success")
                else:
                    flash("Banner não encontrado.", "error")

            elif action == "unpublish" and banner_id:
                banner = (
                    db.session.query(PublicBanner)
                    .filter(PublicBanner.id == banner_id, PublicBanner.school_id == school_uuid)
                    .first()
                )
                if banner:
                    banner.status = PublicContentStatus.DRAFT
                    banner.updated_by_id = current_user.id
                    db.session.commit()
                    flash("Banner movido para rascunho.", "success")
                else:
                    flash("Banner não encontrado.", "error")

        except Exception as exc:
            db.session.rollback()
            flash(f"Erro ao processar banner: {exc}", "error")

        return redirect(url_for("portal_management.manage_banners"))

    banners = (
        db.session.query(PublicBanner)
        .filter(PublicBanner.school_id == school_uuid)
        .order_by(PublicBanner.created_at.desc())
        .all()
    )

    return render_template(
        "portal/banners.html",
        banners=banners,
        statuses=list(PublicContentStatus),
    )


@portal_management.route("/content/testimonials", methods=["GET", "POST"])
@login_required
def manage_testimonials():
    """Manage testimonials displayed on the landing page."""
    if not _check_portal_access():
        flash("Acesso negado. Apenas administradores e secretários podem acessar esta página.", "error")
        return redirect(url_for("dashboard_views.index"))

    school_uuid = _parse_uuid(getattr(current_user, "school_id", None))
    if not school_uuid:
        flash("Seu usuário não possui escola associada. Entre em contato com o suporte.", "error")
        return redirect(url_for("portal_management.portal"))

    if request.method == "POST":
        action = request.form.get("action", "").lower()
        testimonial_id = _parse_uuid(request.form.get("testimonial_id"))

        try:
            if action == "create":
                rating = int(request.form.get("rating", 5) or 5)
                testimonial = Testimonial(
                    school_id=school_uuid,
                    customer_name=request.form.get("customer_name", "").strip(),
                    customer_role=request.form.get("customer_role", "").strip(),
                    customer_email=request.form.get("customer_email", "").strip() or None,
                    customer_company=request.form.get("customer_company", "").strip() or None,
                    testimonial_text=request.form.get("testimonial_text", "").strip(),
                    rating=max(1, min(rating, 5)),
                    is_published=request.form.get("is_published") == "on",
                    is_featured=request.form.get("is_featured") == "on",
                    created_by_id=current_user.id,
                )
                db.session.add(testimonial)
                db.session.commit()
                flash("Depoimento criado com sucesso.", "success")

            elif action == "update" and testimonial_id:
                testimonial = (
                    db.session.query(Testimonial)
                    .filter(Testimonial.id == testimonial_id, Testimonial.school_id == school_uuid)
                    .first()
                )
                if not testimonial:
                    flash("Depoimento não encontrado.", "error")
                else:
                    rating = int(request.form.get("rating", testimonial.rating) or testimonial.rating or 5)
                    testimonial.customer_name = request.form.get("customer_name", "").strip()
                    testimonial.customer_role = request.form.get("customer_role", "").strip()
                    testimonial.customer_email = request.form.get("customer_email", "").strip() or None
                    testimonial.customer_company = request.form.get("customer_company", "").strip() or None
                    testimonial.testimonial_text = request.form.get("testimonial_text", "").strip()
                    testimonial.rating = max(1, min(rating, 5))
                    testimonial.is_published = request.form.get("is_published") == "on"
                    testimonial.is_featured = request.form.get("is_featured") == "on"
                    db.session.commit()
                    flash("Depoimento atualizado com sucesso.", "success")

            elif action == "delete" and testimonial_id:
                testimonial = (
                    db.session.query(Testimonial)
                    .filter(Testimonial.id == testimonial_id, Testimonial.school_id == school_uuid)
                    .first()
                )
                if testimonial:
                    db.session.delete(testimonial)
                    db.session.commit()
                    flash("Depoimento excluído.", "success")
                else:
                    flash("Depoimento não encontrado.", "error")

            elif action in {"publish", "unpublish"} and testimonial_id:
                testimonial = (
                    db.session.query(Testimonial)
                    .filter(Testimonial.id == testimonial_id, Testimonial.school_id == school_uuid)
                    .first()
                )
                if testimonial:
                    testimonial.is_published = action == "publish"
                    db.session.commit()
                    flash(
                        "Depoimento publicado." if action == "publish" else "Depoimento despublicado.",
                        "success",
                    )
                else:
                    flash("Depoimento não encontrado.", "error")

        except Exception as exc:
            db.session.rollback()
            flash(f"Erro ao processar depoimento: {exc}", "error")

        return redirect(url_for("portal_management.manage_testimonials"))

    testimonials = (
        db.session.query(Testimonial)
        .filter(Testimonial.school_id == school_uuid)
        .order_by(Testimonial.created_at.desc())
        .all()
    )

    return render_template(
        "portal/testimonials.html",
        testimonials=testimonials,
    )


@portal_management.route("/content/highlights", methods=["GET", "POST"])
@login_required
def manage_highlights():
    """Manage course highlights for landing page."""
    if not _check_portal_access():
        flash("Acesso negado. Apenas administradores e secretários podem acessar esta página.", "error")
        return redirect(url_for("dashboard_views.index"))

    school_uuid = _parse_uuid(getattr(current_user, "school_id", None))
    if not school_uuid:
        flash("Seu usuário não possui escola associada. Entre em contato com o suporte.", "error")
        return redirect(url_for("portal_management.portal"))

    if request.method == "POST":
        action = request.form.get("action", "").lower()
        if not action:
            action = request.args.get("action", "").lower()
        highlight_id = _parse_uuid(request.form.get("highlight_id"))
        if not highlight_id:
            highlight_id = _parse_uuid(request.args.get("highlight_id"))

        try:
            if action == "create":
                course_id = _parse_uuid(request.form.get("course_id"))
                if not course_id:
                    flash("Selecione um curso válido.", "error")
                else:
                    highlight = PublicCourseHighlight(
                        school_id=school_uuid,
                        course_id=course_id,
                        headline=request.form.get("headline", "").strip(),
                        description=request.form.get("description", "").strip() or None,
                        display_order=int(request.form.get("display_order", 0) or 0),
                        status=PublicContentStatus(
                            request.form.get("status", PublicContentStatus.DRAFT.value)
                        ),
                        created_by_id=current_user.id,
                        updated_by_id=current_user.id,
                    )
                    db.session.add(highlight)
                    db.session.commit()
                    flash("Destaque criado com sucesso.", "success")

            elif action in {"update", "upload"} and highlight_id:
                highlight = (
                    db.session.query(PublicCourseHighlight)
                    .filter(
                        PublicCourseHighlight.id == highlight_id,
                        PublicCourseHighlight.school_id == school_uuid,
                    )
                    .first()
                )
                if not highlight:
                    flash("Destaque não encontrado.", "error")
                else:
                    file_storage = request.files.get("file") if request.files else None
                    if file_storage and file_storage.filename:
                        previous_school = context.get_school_id()
                        previous_tenant = context.get_tenant_code()
                        tenant_code = getattr(getattr(current_user, "school", None), "tenant_code", None)
                        context.set_school_context(str(school_uuid), tenant_code)
                        try:
                            upload = FileUploadService(db.session).upload_file(
                                file_storage,
                                uploaded_by=current_user.id,
                                entity_type="public_course_highlight",
                                entity_id=highlight.id,
                                is_public=True,
                                file_type="image",
                            )
                            highlight.media_id = upload.id
                        finally:
                            context.set_school_context(previous_school, previous_tenant)
                    elif action == "upload":
                        flash("Selecione um arquivo válido para upload.", "error")

                    course_id = _parse_uuid(request.form.get("course_id")) or highlight.course_id
                    highlight.course_id = course_id
                    highlight.headline = request.form.get("headline", "").strip()
                    highlight.description = request.form.get("description", "").strip() or None
                    highlight.display_order = int(request.form.get("display_order", highlight.display_order) or 0)
                    highlight.status = PublicContentStatus(
                        request.form.get("status", highlight.status.value)
                    )
                    highlight.updated_by_id = current_user.id
                    db.session.commit()
                    flash(
                        "Imagem atualizada com sucesso."
                        if action == "upload" and file_storage and file_storage.filename
                        else "Destaque atualizado com sucesso.",
                        "success",
                    )

            elif action == "delete" and highlight_id:
                highlight = (
                    db.session.query(PublicCourseHighlight)
                    .filter(
                        PublicCourseHighlight.id == highlight_id,
                        PublicCourseHighlight.school_id == school_uuid,
                    )
                    .first()
                )
                if highlight:
                    db.session.delete(highlight)
                    db.session.commit()
                    flash("Destaque excluído.", "success")
                else:
                    flash("Destaque não encontrado.", "error")

            elif action in {"publish", "unpublish"} and highlight_id:
                highlight = (
                    db.session.query(PublicCourseHighlight)
                    .filter(
                        PublicCourseHighlight.id == highlight_id,
                        PublicCourseHighlight.school_id == school_uuid,
                    )
                    .first()
                )
                if highlight:
                    highlight.status = (
                        PublicContentStatus.PUBLISHED
                        if action == "publish"
                        else PublicContentStatus.DRAFT
                    )
                    highlight.updated_by_id = current_user.id
                    db.session.commit()
                    flash(
                        "Destaque publicado." if action == "publish" else "Destaque movido para rascunho.",
                        "success",
                    )
                else:
                    flash("Destaque não encontrado.", "error")

            elif action in {"move_up", "move_down"} and highlight_id:
                highlight = (
                    db.session.query(PublicCourseHighlight)
                    .filter(
                        PublicCourseHighlight.id == highlight_id,
                        PublicCourseHighlight.school_id == school_uuid,
                    )
                    .first()
                )
                if not highlight:
                    flash("Destaque não encontrado.", "error")
                else:
                    delta = -1 if action == "move_up" else 1
                    highlight.display_order = (highlight.display_order or 0) + delta
                    highlight.updated_by_id = current_user.id
                    db.session.commit()
                    flash("Ordem atualizada.", "success")

        except Exception as exc:
            db.session.rollback()
            flash(f"Erro ao processar destaque: {exc}", "error")

        return redirect(url_for("portal_management.manage_highlights"))

    highlights = (
        db.session.query(PublicCourseHighlight)
        .filter(PublicCourseHighlight.school_id == school_uuid)
        .order_by(PublicCourseHighlight.display_order.asc())
        .all()
    )
    courses = (
        db.session.query(Course)
        .filter(Course.school_id == school_uuid, Course.is_active.is_(True))
        .order_by(Course.display_order.asc(), Course.name.asc())
        .all()
    )
    courses_map = {course.id: course for course in courses}

    return render_template(
        "portal/highlights.html",
        highlights=highlights,
        courses=courses,
        courses_map=courses_map,
        statuses=list(PublicContentStatus),
    )


@portal_management.route("/content/highlights/reorder", methods=["POST"])
@login_required
def reorder_highlights():
    if not _check_portal_access():
        return jsonify({"error": "Acesso negado"}), 403

    school_uuid = _parse_uuid(getattr(current_user, "school_id", None))
    if not school_uuid:
        return jsonify({"error": "Usuário sem escola"}), 400

    order_param = request.form.get("order", "")
    if not order_param:
        return jsonify({"error": "Lista de destaques vazia"}), 400

    highlight_ids = []
    for value in order_param.split(","):
        highlight_uuid = _parse_uuid(value)
        if highlight_uuid:
            highlight_ids.append(highlight_uuid)

    if not highlight_ids:
        return jsonify({"error": "Nenhum destaque válido informado"}), 400

    highlights = (
        db.session.query(PublicCourseHighlight)
        .filter(
            PublicCourseHighlight.school_id == school_uuid,
            PublicCourseHighlight.id.in_(highlight_ids),
        )
        .all()
    )

    highlight_lookup = {item.id: item for item in highlights}

    try:
        for index, highlight_id in enumerate(highlight_ids):
            highlight = highlight_lookup.get(highlight_id)
            if not highlight:
                continue
            if highlight.display_order != index:
                highlight.display_order = index
                highlight.updated_by_id = current_user.id
        db.session.commit()
    except Exception as exc:  # pragma: no cover - defensive
        db.session.rollback()
        return jsonify({"error": str(exc)}), 500

    return jsonify({"status": "ok"})


@portal_management.route("/leads", methods=["GET"])
@login_required
def leads():
    """Manage portal leads (trial lessons and contacts)."""
    if not _check_portal_access():
        flash("Acesso negado. Apenas administradores e secretários podem acessar esta página.", "error")
        return redirect(url_for("dashboard_views.index"))

    school_id = getattr(current_user, "school_id", None)
    service = PublicPortalService(db.session, school_id=str(school_id) if school_id else None)

    # Get filter parameters
    status_filter = request.args.get('status', 'all')
    type_filter = request.args.get('type', 'all')  # trial_lesson, contact, all

    # Get leads data
    trial_requests = service.get_trial_lesson_requests(
        status_filter if type_filter in ['trial_lesson', 'all'] else None,
        school_id=str(school_id) if school_id else None,
    )
    contact_requests = service.get_contact_requests(
        status_filter if type_filter in ['contact', 'all'] else None,
        school_id=str(school_id) if school_id else None,
    )

    stats = service.get_leads_stats(school_id=str(school_id) if school_id else None)

    return render_template("portal/leads.html",
                         trial_requests=trial_requests,
                         contact_requests=contact_requests,
                         stats=stats,
                         filters={'status': status_filter, 'type': type_filter})


@portal_management.route("/leads/trial/<request_id>", methods=["GET", "POST"])
@login_required
def manage_trial_request(request_id):
    """Manage individual trial lesson request."""
    if not _check_portal_access():
        flash("Acesso negado. Apenas administradores e secretários podem acessar esta página.", "error")
        return redirect(url_for("portal_management.leads"))

    school_id = getattr(current_user, "school_id", None)
    service = PublicPortalService(db.session, school_id=str(school_id) if school_id else None)
    request_data = service.get_trial_lesson_request(request_id)

    if not request_data:
        flash("Solicitação não encontrada.", "error")
        return redirect(url_for("portal_management.leads"))

    if request.method == "POST":
        action = request.form.get('action')
        notes = request.form.get('notes')

        if action == 'contact':
            success = service.mark_trial_request_contacted(request_id, current_user.id, notes)
            if success:
                flash("Solicitação marcada como contactada.", "success")
            else:
                flash("Erro ao atualizar solicitação.", "error")

        elif action == 'convert':
            # Convert to student enrollment
            success = service.convert_trial_to_enrollment(request_id, current_user.id)
            if success:
                flash("Solicitação convertida em matrícula com sucesso!", "success")
            else:
                flash("Erro ao converter solicitação.", "error")

        elif action == 'close':
            success = service.close_trial_request(request_id, notes)
            if success:
                flash("Solicitação fechada.", "success")
            else:
                flash("Erro ao fechar solicitação.", "error")

        return redirect(url_for("portal_management.manage_trial_request", request_id=request_id))

    return render_template("portal/trial_request.html", request=request_data)


@portal_management.route("/leads/contact/<request_id>", methods=["GET", "POST"])
@login_required
def manage_contact_request(request_id):
    """Manage individual contact request."""
    if not _check_portal_access():
        flash("Acesso negado. Apenas administradores e secretários podem acessar esta página.", "error")
        return redirect(url_for("portal_management.leads"))

    school_id = getattr(current_user, "school_id", None)
    service = PublicPortalService(db.session, school_id=str(school_id) if school_id else None)
    request_data = service.get_contact_request(request_id)

    if not request_data:
        flash("Solicitação não encontrada.", "error")
        return redirect(url_for("portal_management.leads"))

    if request.method == "POST":
        action = request.form.get('action')
        response = request.form.get('response')

        if action == 'respond':
            success = service.respond_to_contact_request(request_id, current_user.id, response)
            if success:
                flash("Resposta enviada com sucesso.", "success")
            else:
                flash("Erro ao enviar resposta.", "error")

        elif action == 'close':
            success = service.close_contact_request(request_id)
            if success:
                flash("Solicitação fechada.", "success")
            else:
                flash("Erro ao fechar solicitação.", "error")

        return redirect(url_for("portal_management.manage_contact_request", request_id=request_id))

    return render_template("portal/contact_request.html", request=request_data)


@portal_management.route("/analytics", methods=["GET"])
@login_required
def analytics():
    """Portal analytics dashboard."""
    if not _check_portal_access():
        flash("Acesso negado. Apenas administradores e secretários podem acessar esta página.", "error")
        return redirect(url_for("dashboard_views.index"))

    school_id = getattr(current_user, "school_id", None)
    service = PublicPortalService(db.session, school_id=str(school_id) if school_id else None)

    # Get date range
    days = request.args.get('days', 30, type=int)

    analytics_data = service.get_portal_analytics(days, school_id=str(school_id) if school_id else None)
    leads_stats = service.get_leads_stats(school_id=str(school_id) if school_id else None)

    return render_template(
        "portal/analytics.html",
        analytics_data=analytics_data,
        leads_stats=leads_stats,
        days=days,
    )