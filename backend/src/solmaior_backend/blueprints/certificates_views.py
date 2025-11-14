from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for, send_file
from flask_login import current_user, login_required
import io

from solmaior_backend.extensions import db
from solmaior_backend.services.certificate_service import CertificateService

certificates_views = Blueprint("certificates_views", __name__, url_prefix="/certificates")


@certificates_views.route("/")
@login_required
def list_certificates():
    """List certificates with filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    student_name = request.args.get('student_name')
    certificate_type = request.args.get('certificate_type')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    service = CertificateService(db.session)
    result = service.list_certificates(
        school_id=current_user.school_id,
        page=page,
        per_page=per_page,
        student_name=student_name,
        certificate_type=certificate_type,
        date_from=date_from,
        date_to=date_to,
    )

    return render_template(
        "certificates/list.html",
        certificates=result.items,
        pagination=result,
        filters={
            'student_name': student_name,
            'certificate_type': certificate_type,
            'date_from': date_from,
            'date_to': date_to,
        }
    )


@certificates_views.route("/generate/<student_id>", methods=["POST"])
@login_required
def generate_certificate(student_id):
    """Generate certificate for student."""
    certificate_type = request.form.get('certificate_type', 'completion')
    custom_text = request.form.get('custom_text')

    service = CertificateService(db.session)
    certificate = service.generate_certificate(
        student_id=student_id,
        certificate_type=certificate_type,
        custom_text=custom_text,
        school_id=current_user.school_id,
        issued_by=current_user.id
    )

    if certificate:
        flash("Certificado gerado com sucesso.", "success")
    else:
        flash("Erro ao gerar certificado.", "error")

    return redirect(url_for("certificates_views.list_certificates"))


@certificates_views.route("/download/<certificate_id>")
@login_required
def download_certificate(certificate_id):
    """Download certificate PDF."""
    service = CertificateService(db.session)
    pdf_data = service.generate_pdf(certificate_id, current_user.school_id)

    if pdf_data:
        return send_file(
            io.BytesIO(pdf_data),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'certificado_{certificate_id}.pdf'
        )
    else:
        flash("Erro ao gerar PDF do certificado.", "error")
        return redirect(url_for("certificates_views.list_certificates"))


@certificates_views.route("/public/<certificate_code>")
def public_certificate(certificate_code):
    """Public certificate validation page."""
    service = CertificateService(db.session)
    certificate = service.validate_certificate(certificate_code)

    if not certificate:
        return render_template("certificates/invalid.html"), 404

    return render_template("certificates/public.html", certificate=certificate)