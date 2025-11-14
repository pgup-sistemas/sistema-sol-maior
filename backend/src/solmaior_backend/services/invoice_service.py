"""Service for managing invoices and invoice items."""

from __future__ import annotations

import io
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    SimpleDocTemplate,
    Image,
)
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from solmaior_backend.db.models.core import (
    Invoice,
    InvoiceItem,
    Payment,
    School,
    Student,
)
from solmaior_backend.services.base import TenantService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError
from solmaior_backend.utils.email import EmailMessage, send_email


class InvoiceService(TenantService):
    """Service for invoice management."""

    def create_invoice(
        self,
        student_id: UUID,
        issue_date: date,
        due_date: date,
        items: list[dict],
        invoice_number: Optional[str] = None,
        discount: Decimal = Decimal("0.00"),
        taxes: Decimal = Decimal("0.00"),
        notes: Optional[str] = None,
    ) -> Invoice:
        """Create a new invoice with items."""
        school_id = self._current_school_id()
        student_id = self._normalize_uuid(student_id, "student_id")
        
        # Validate student
        student = self.session.get(Student, student_id)
        if not student or student.school_id != school_id:
            raise NotFoundError(f"Student {student_id} not found")
        
        # Validate dates
        if due_date < issue_date:
            raise ValidationError("Due date must be on or after issue date")

        # Validate items
        if not items:
            raise ValidationError("Invoice must have at least one item")

        # Auto-generate invoice number if not provided
        if not invoice_number:
            invoice_number = self.generate_invoice_number()

        # Calculate subtotal from items
        subtotal = Decimal("0.00")
        for item_data in items:
            quantity = item_data.get("quantity", 1)
            unit_price = Decimal(str(item_data.get("unit_price", 0)))
            subtotal += unit_price * Decimal(str(quantity))

        # Calculate total
        total = subtotal - discount + taxes

        if total < 0:
            raise ValidationError("Invoice total cannot be negative")

        # Create invoice
        invoice = Invoice(
            school_id=school_id,
            student_id=student_id,
            invoice_number=invoice_number,
            issue_date=issue_date,
            due_date=due_date,
            subtotal=subtotal,
            discount=discount,
            taxes=taxes,
            total=total,
            status="draft",
            notes=notes,
        )
        
        self.session.add(invoice)
        self.session.flush()  # Get invoice ID
        
        # Create invoice items
        for item_data in items:
            self._create_invoice_item(
                invoice_id=invoice.id,
                description=item_data["description"],
                quantity=item_data.get("quantity", 1),
                unit_price=Decimal(str(item_data["unit_price"])),
            )
        
        return invoice

    def _create_invoice_item(
        self,
        invoice_id: UUID,
        description: str,
        quantity: int,
        unit_price: Decimal,
    ) -> InvoiceItem:
        """Create an invoice item."""
        if quantity <= 0:
            raise ValidationError("Quantity must be greater than zero")
        
        if unit_price < 0:
            raise ValidationError("Unit price cannot be negative")
        
        total = unit_price * Decimal(str(quantity))
        
        item = InvoiceItem(
            invoice_id=invoice_id,
            description=description,
            quantity=quantity,
            unit_price=unit_price,
            total=total,
        )
        
        self.session.add(item)
        self.session.flush()
        return item

    def get_invoice(self, invoice_id: UUID, include_items: bool = False) -> Invoice:
        """Get an invoice by ID."""
        school_id = self._current_school_id()
        invoice_id = self._normalize_uuid(invoice_id, "invoice_id")
        
        invoice = self.session.execute(
            select(Invoice).where(
                Invoice.id == invoice_id,
                Invoice.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not invoice:
            raise NotFoundError(f"Invoice {invoice_id} not found")
        
        if include_items:
            # Eager load items
            items = self.session.execute(
                select(InvoiceItem).where(InvoiceItem.invoice_id == invoice_id)
            ).scalars().all()
            invoice._items = list(items)  # Add to invoice object
        
        return invoice

    def get_invoice_by_number(self, invoice_number: str) -> Invoice:
        """Get an invoice by number."""
        school_id = self._current_school_id()
        
        invoice = self.session.execute(
            select(Invoice).where(
                Invoice.invoice_number == invoice_number,
                Invoice.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not invoice:
            raise NotFoundError(f"Invoice {invoice_number} not found")
        
        return invoice

    def list_invoices(
        self,
        student_id: Optional[UUID] = None,
        status: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Invoice], int]:
        """List invoices with pagination."""
        school_id = self._current_school_id()
        
        query = select(Invoice).where(Invoice.school_id == school_id)
        
        if student_id:
            student_id = self._normalize_uuid(student_id, "student_id")
            query = query.where(Invoice.student_id == student_id)
        
        if status:
            query = query.where(Invoice.status == status)
        
        if start_date:
            query = query.where(Invoice.issue_date >= start_date)
        
        if end_date:
            query = query.where(Invoice.issue_date <= end_date)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()
        
        # Get items
        query = query.order_by(Invoice.created_at.desc()).limit(limit).offset(offset)
        invoices = list(self.session.execute(query).scalars().all())
        
        return invoices, total

    def list_invoice_items(self, invoice_id: UUID) -> list[InvoiceItem]:
        """List all items for an invoice."""
        invoice_id = self._normalize_uuid(invoice_id, "invoice_id")
        
        # Verify invoice exists and belongs to school
        self.get_invoice(invoice_id)
        
        items = self.session.execute(
            select(InvoiceItem).where(
                InvoiceItem.invoice_id == invoice_id
            ).order_by(InvoiceItem.created_at)
        ).scalars().all()
        
        return list(items)

    def update_invoice(
        self,
        invoice_id: UUID,
        **updates,
    ) -> Invoice:
        """Update an invoice."""
        invoice = self.get_invoice(invoice_id)
        
        # Only allow updates to draft invoices
        if invoice.status not in ["draft"]:
            # Only certain fields can be updated after draft
            allowed_fields = {"status", "pdf_url", "payment_id", "notes"}
        else:
            allowed_fields = {
                "due_date", "discount", "taxes", "status",
                "pdf_url", "payment_id", "notes"
            }
        
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(invoice, field, value)
        
        # Recalculate total if discount or taxes changed
        if "discount" in updates or "taxes" in updates:
            invoice.total = invoice.subtotal - invoice.discount + invoice.taxes
        
        self.session.flush()
        return invoice

    def mark_invoice_sent(self, invoice_id: UUID) -> Invoice:
        """Mark an invoice as sent."""
        invoice = self.get_invoice(invoice_id)
        
        if invoice.status != "draft":
            raise ValidationError("Only draft invoices can be marked as sent")
        
        invoice.status = "sent"
        self.session.flush()
        return invoice

    def mark_invoice_paid(
        self,
        invoice_id: UUID,
        payment_id: Optional[UUID] = None,
    ) -> Invoice:
        """Mark an invoice as paid."""
        invoice = self.get_invoice(invoice_id)
        
        if invoice.status == "paid":
            raise ValidationError("Invoice is already paid")
        
        if invoice.status == "cancelled":
            raise ValidationError("Cannot mark cancelled invoice as paid")
        
        invoice.status = "paid"
        if payment_id:
            invoice.payment_id = self._normalize_uuid(payment_id, "payment_id")
        
        self.session.flush()
        return invoice

    def mark_invoice_overdue(self, invoice_id: UUID) -> Invoice:
        """Mark an invoice as overdue."""
        invoice = self.get_invoice(invoice_id)
        
        if invoice.status == "paid":
            raise ValidationError("Cannot mark paid invoice as overdue")
        
        if invoice.status == "cancelled":
            raise ValidationError("Cannot mark cancelled invoice as overdue")
        
        invoice.status = "overdue"
        self.session.flush()
        return invoice

    def cancel_invoice(self, invoice_id: UUID) -> Invoice:
        """Cancel an invoice."""
        invoice = self.get_invoice(invoice_id)
        
        if invoice.status == "paid":
            raise ValidationError("Cannot cancel paid invoice")
        
        invoice.status = "cancelled"
        self.session.flush()
        return invoice

    def generate_invoice_number(self, prefix: str = "INV") -> str:
        """Generate a unique invoice number."""
        school_id = self._current_school_id()
        
        # Get the count of invoices for this school
        count = self.session.execute(
            select(func.count()).select_from(Invoice).where(
                Invoice.school_id == school_id
            )
        ).scalar_one()
        
        # Generate number: PREFIX-YYYY-NNNNNN
        year = datetime.now().year
        number = f"{prefix}-{year}-{count + 1:06d}"
        
        # Ensure uniqueness
        exists = self.session.execute(
            select(func.count()).select_from(Invoice).where(
                Invoice.school_id == school_id,
                Invoice.invoice_number == number,
            )
        ).scalar_one()
        
        if exists:
            # Add timestamp suffix if collision
            number = f"{number}-{datetime.now().strftime('%H%M%S')}"
        
        return number

    def process_overdue_invoices(self) -> list[Invoice]:
        """Mark all unpaid invoices past due date as overdue."""
        school_id = self._current_school_id()
        today = date.today()
        
        invoices = self.session.execute(
            select(Invoice).where(
                Invoice.school_id == school_id,
                Invoice.status.in_(["draft", "sent"]),
                Invoice.due_date < today,
            )
        ).scalars().all()
        
        overdue_invoices = []
        for invoice in invoices:
            invoice.status = "overdue"
            overdue_invoices.append(invoice)
        
        self.session.flush()
        return overdue_invoices

    def get_invoice_stats(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> dict:
        """Get invoice statistics."""
        school_id = self._current_school_id()
        
        query = select(Invoice).where(Invoice.school_id == school_id)
        
        if start_date:
            query = query.where(Invoice.issue_date >= start_date)
        if end_date:
            query = query.where(Invoice.issue_date <= end_date)
        
        invoices = self.session.execute(query).scalars().all()
        
        stats = {
            "total_invoices": len(invoices),
            "draft_count": sum(1 for inv in invoices if inv.status == "draft"),
            "sent_count": sum(1 for inv in invoices if inv.status == "sent"),
            "paid_count": sum(1 for inv in invoices if inv.status == "paid"),
            "overdue_count": sum(1 for inv in invoices if inv.status == "overdue"),
            "cancelled_count": sum(1 for inv in invoices if inv.status == "cancelled"),
            "total_amount": sum(inv.total for inv in invoices),
            "paid_amount": sum(inv.total for inv in invoices if inv.status == "paid"),
            "pending_amount": sum(
                inv.total for inv in invoices
                if inv.status in ["draft", "sent"]
            ),
            "overdue_amount": sum(
                inv.total for inv in invoices
                if inv.status == "overdue"
            ),
        }

        return stats

    def generate_pdf(self, invoice_id: UUID) -> bytes:
        """Generate PDF for an invoice."""
        # Get invoice with items
        invoice = self.get_invoice(invoice_id, include_items=True)
        school_id = self._current_school_id()

        # Get school info
        school = self.session.execute(
            select(School).where(School.id == school_id)
        ).scalar_one()

        # Get student info
        student = self.session.get(Student, invoice.student_id)

        # Create PDF buffer
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []

        # Custom styles
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=20,
            spaceAfter=30,
            alignment=1  # Center
        )
        header_style = ParagraphStyle(
            'Header',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=10
        )
        table_header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontSize=10,
            fontName='Helvetica-Bold'
        )

        # School logo (if available)
        if school.logo_url:
            try:
                # For now, skip logo as we don't have file handling
                pass
            except:
                pass

        # School header
        school_info = f"""
        <b>{school.name}</b><br/>
        {school.address or ''}<br/>
        {school.city or ''}, {school.state or ''} {school.zip_code or ''}<br/>
        {school.country or ''}<br/>
        Email: {school.contact_email}<br/>
        Phone: {school.contact_phone or ''}
        """
        story.append(Paragraph(school_info, header_style))
        story.append(Spacer(1, 20))

        # Invoice title
        story.append(Paragraph("INVOICE", title_style))
        story.append(Spacer(1, 20))

        # Invoice details
        invoice_details = f"""
        <b>Invoice Number:</b> {invoice.invoice_number}<br/>
        <b>Issue Date:</b> {invoice.issue_date.strftime('%d/%m/%Y')}<br/>
        <b>Due Date:</b> {invoice.due_date.strftime('%d/%m/%Y')}<br/>
        <b>Status:</b> {invoice.status.title()}
        """
        story.append(Paragraph(invoice_details, header_style))
        story.append(Spacer(1, 20))

        # Bill to
        bill_to = f"""
        <b>Bill To:</b><br/>
        {student.name}<br/>
        {student.address or ''}<br/>
        {student.city or ''}, {student.state or ''} {student.zip_code or ''}<br/>
        Email: {student.email or ''}<br/>
        Phone: {student.phone or ''}
        """
        story.append(Paragraph(bill_to, header_style))
        story.append(Spacer(1, 20))

        # Items table
        if hasattr(invoice, '_items') and invoice._items:
            # Table data
            data = [['Description', 'Qty', 'Unit Price', 'Total']]
            for item in invoice._items:
                data.append([
                    item.description,
                    str(item.quantity),
                    f"R$ {item.unit_price:.2f}",
                    f"R$ {item.total:.2f}"
                ])

            # Add totals
            data.append(['', '', 'Subtotal:', f"R$ {invoice.subtotal:.2f}"])
            if invoice.discount > 0:
                data.append(['', '', 'Discount:', f"-R$ {invoice.discount:.2f}"])
            if invoice.taxes > 0:
                data.append(['', '', 'Taxes:', f"R$ {invoice.taxes:.2f}"])
            data.append(['', '', '<b>Total:</b>', f"<b>R$ {invoice.total:.2f}</b>"])

            # Create table
            table = Table(data, colWidths=[3*inch, 0.5*inch, 1*inch, 1*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTNAME', (-2, -1), (-1, -1), 'Helvetica-Bold'),
            ]))
            story.append(table)

        # Notes
        if invoice.notes:
            story.append(Spacer(1, 20))
            story.append(Paragraph(f"<b>Notes:</b> {invoice.notes}", styles['Normal']))

        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()

    def send_by_email(self, invoice_id: UUID, recipient_email: str) -> None:
        """Send invoice PDF by email."""
        # Get invoice
        invoice = self.get_invoice(invoice_id)

        # Get student
        student = self.session.get(Student, invoice.student_id)

        # Generate PDF
        pdf_data = self.generate_pdf(invoice_id)

        # Create email message
        subject = f"Invoice {invoice.invoice_number} - {student.name}"
        body = f"""
        Dear {student.name},

        Please find attached your invoice {invoice.invoice_number}.

        Invoice Details:
        - Number: {invoice.invoice_number}
        - Issue Date: {invoice.issue_date.strftime('%d/%m/%Y')}
        - Due Date: {invoice.due_date.strftime('%d/%m/%Y')}
        - Total Amount: R$ {invoice.total:.2f}

        Thank you for your business!

        Best regards,
        SolMaior Team
        """

        # For now, just log the email (placeholder implementation)
        # In a real implementation, you'd attach the PDF
        message = EmailMessage(
            subject=subject,
            sender="noreply@solmaior.com",  # Should come from config
            recipients=[recipient_email],
            body=body,
            html=None
        )

        send_email(message)

        # Mark invoice as sent if it was draft
        if invoice.status == "draft":
            invoice.status = "sent"
            self.session.flush()
