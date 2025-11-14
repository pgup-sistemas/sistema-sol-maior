from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for, send_file
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename
import os

from solmaior_backend.extensions import db
from solmaior_backend.services.educational_material_service import EducationalMaterialService

materials_views = Blueprint("materials_views", __name__, url_prefix="/materials")


@materials_views.route("/")
@login_required
def list_materials():
    """List educational materials with filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    material_type = request.args.get('material_type')
    subject = request.args.get('subject')
    is_paid = request.args.get('is_paid')
    search = request.args.get('search')

    service = EducationalMaterialService(db.session)
    result = service.list_materials(
        school_id=current_user.school_id,
        page=page,
        per_page=per_page,
        material_type=material_type,
        subject=subject,
        is_paid=is_paid,
        search=search,
    )

    return render_template(
        "materials/list.html",
        materials=result.items,
        pagination=result,
        filters={
            'material_type': material_type,
            'subject': subject,
            'is_paid': is_paid,
            'search': search,
        }
    )


@materials_views.route("/upload", methods=["POST"])
@login_required
def upload_material():
    """Upload new educational material."""
    if 'file' not in request.files:
        flash("Nenhum arquivo selecionado.", "error")
        return redirect(url_for("materials_views.list_materials"))

    file = request.files['file']
    if file.filename == '':
        flash("Nenhum arquivo selecionado.", "error")
        return redirect(url_for("materials_views.list_materials"))

    # Get form data
    title = request.form.get('title')
    description = request.form.get('description')
    material_type = request.form.get('material_type')
    subject = request.form.get('subject')
    is_paid = request.form.get('is_paid') == 'true'
    price = float(request.form.get('price', 0)) if is_paid else 0

    service = EducationalMaterialService(db.session)
    success = service.upload_material(
        file=file,
        title=title,
        description=description,
        material_type=material_type,
        subject=subject,
        is_paid=is_paid,
        price=price,
        uploaded_by=current_user.id,
        school_id=current_user.school_id
    )

    if success:
        flash("Material educacional enviado com sucesso.", "success")
    else:
        flash("Erro ao enviar material educacional.", "error")

    return redirect(url_for("materials_views.list_materials"))


@materials_views.route("/download/<material_id>")
@login_required
def download_material(material_id):
    """Download educational material."""
    service = EducationalMaterialService(db.session)
    file_path, filename = service.get_download_path(material_id, current_user.school_id)

    if file_path and os.path.exists(file_path):
        return send_file(file_path, as_attachment=True, download_name=filename)
    else:
        flash("Arquivo não encontrado.", "error")
        return redirect(url_for("materials_views.list_materials"))


@materials_views.route("/purchase/<material_id>", methods=["POST"])
@login_required
def purchase_material(material_id):
    """Purchase paid educational material."""
    service = EducationalMaterialService(db.session)
    success = service.purchase_material(material_id, current_user.id, current_user.school_id)

    if success:
        flash("Material adquirido com sucesso.", "success")
    else:
        flash("Erro ao adquirir material.", "error")

    return redirect(url_for("materials_views.list_materials"))


@materials_views.route("/<material_id>/delete", methods=["POST"])
@login_required
def delete_material(material_id):
    """Delete educational material."""
    service = EducationalMaterialService(db.session)
    success = service.delete_material(material_id, current_user.school_id)

    if success:
        flash("Material removido com sucesso.", "success")
    else:
        flash("Erro ao remover material.", "error")

    return redirect(url_for("materials_views.list_materials"))