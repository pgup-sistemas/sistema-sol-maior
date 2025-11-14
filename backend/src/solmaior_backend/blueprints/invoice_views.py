from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for, send_file
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.invoice_service import InvoiceService

invoice_views = Blueprint("invoice_views", __name__, url_prefix="/invoices")


@invoice_views.route("/")
@login_required
def list_invoices():
    """List invoices with filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    student_name = request.args.get('student_name')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    service = InvoiceService(db.session)
    invoices, total = service.list_invoices(
        status=status,
        start_date=date_from,
        end_date=date_to,
        limit=per_page,
        offset=(page - 1) * per_page,
    )

    # Create pagination info
    pagination = {
        'items': invoices,
        'page': page,
        'per_page': per_page,
        'total': total,
        'pages': (total + per_page - 1) // per_page,
    }

    return render_template(
        "invoices/list.html",
        invoices=invoices,
        pagination=pagination,
        filters={
            'status': status,
            'student_name': student_name,
            'date_from': date_from,
            'date_to': date_to,
        }
    )


@invoice_views.route("/<invoice_id>")
@login_required
def invoice_detail(invoice_id):
    """Show invoice details."""
    service = InvoiceService(db.session)
    try:
        invoice = service.get_invoice(invoice_id)
        return render_template("invoices/view.html", invoice=invoice)
    except Exception as e:
        flash(f"Fatura não encontrada: {str(e)}", "error")
        return redirect(url_for("invoice_views.list_invoices"))


@invoice_views.route("/<invoice_id>/pdf")
@login_required
def download_pdf(invoice_id):
    """Download invoice as PDF."""
    service = InvoiceService(db.session)
    try:
        pdf_data = service.generate_pdf(invoice_id)
        from io import BytesIO
        pdf_buffer = BytesIO(pdf_data)

        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name=f"fatura_{invoice_id}.pdf",
            mimetype='application/pdf'
        )
    except Exception as e:
        flash(f"Erro ao gerar PDF: {str(e)}", "error")
        return redirect(url_for("invoice_views.invoice_detail", invoice_id=invoice_id))


@invoice_views.route("/<invoice_id>/send", methods=["POST"])
@login_required
def send_invoice(invoice_id):
    """Send invoice by email."""
    service = InvoiceService(db.session)
    try:
        # Get invoice to find student email
        invoice = service.get_invoice(invoice_id)
        from solmaior_backend.db.models.core import Student
        student = service.session.get(Student, invoice.student_id)
        if not student or not student.email:
            raise ValueError("Student email not found")

        service.send_by_email(invoice_id, student.email)
        flash("Fatura enviada por email com sucesso.", "success")
    except Exception as e:
        flash(f"Erro ao enviar fatura por email: {str(e)}", "error")

    return redirect(url_for("invoice_views.invoice_detail", invoice_id=invoice_id))


@invoice_views.route("/<invoice_id>/mark-paid", methods=["POST"])
@login_required
def mark_paid(invoice_id):
    """Mark invoice as paid."""
    service = InvoiceService(db.session)
    try:
        service.mark_invoice_paid(invoice_id)
        flash("Fatura marcada como paga.", "success")
    except Exception as e:
        flash(f"Erro ao marcar fatura como paga: {str(e)}", "error")

    return redirect(url_for("invoice_views.invoice_detail", invoice_id=invoice_id))


@invoice_views.route("/<invoice_id>/cancel", methods=["POST"])
@login_required
def cancel_invoice(invoice_id):
    """Cancel invoice."""
    service = InvoiceService(db.session)
    try:
        service.cancel_invoice(invoice_id)
        flash("Fatura cancelada com sucesso.", "success")
    except Exception as e:
        flash(f"Erro ao cancelar fatura: {str(e)}", "error")

    return redirect(url_for("invoice_views.invoice_detail", invoice_id=invoice_id))