"""Payment service classes following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_, or_, desc, asc

from solmaior_backend.extensions import db
from solmaior_backend.api.schemas.payments import (
    ContractCreate, ContractUpdate, InvoiceCreate, InvoiceUpdate,
    PaymentCreate, PaymentUpdate, RenewalCreate, RenewalUpdate,
    ContractSearchRequest, InvoiceSearchRequest, PaymentSearchRequest,
    BulkInvoiceGenerate, PaymentProcessingRequest
)


class ContractService:
    """Service for contract management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_contract(self, contract_data: ContractCreate, school_id: uuid.UUID) -> dict:
        """Create a new contract."""
        from solmaior_backend.db.models.core import Contract, Student, Guardian

        # Validate student and guardian exist
        student = self.db.execute(
            select(Student).where(
                and_(Student.id == contract_data.student_id, Student.school_id == school_id)
            )
        ).scalar_one_or_none()
        
        if not student:
            raise ValueError("Student not found")

        guardian = self.db.execute(
            select(Guardian).where(
                and_(Guardian.id == contract_data.guardian_id, Guardian.school_id == school_id)
            )
        ).scalar_one_or_none()
        
        if not guardian:
            raise ValueError("Guardian not found")

        # Generate contract number
        contract_number = self._generate_contract_number(school_id)

        # Create contract
        contract = Contract(
            id=uuid.uuid4(),
            school_id=school_id,
            contract_number=contract_number,
            **contract_data.dict()
        )

        self.db.add(contract)
        self.db.commit()
        self.db.refresh(contract)

        return contract

    def update_contract(self, contract_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update contract information."""
        from solmaior_backend.db.models.core import Contract

        contract = self.db.execute(
            select(Contract).where(Contract.id == contract_id)
        ).scalar_one_or_none()

        if not contract:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(contract, field):
                setattr(contract, field, value)

        self.db.commit()
        self.db.refresh(contract)

        return contract

    def get_contract_by_id(self, contract_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get contract by ID with tenant validation."""
        from solmaior_backend.db.models.core import Contract

        contract = self.db.execute(
            select(Contract).where(
                and_(Contract.id == contract_id, Contract.school_id == school_id)
            )
        ).scalar_one_or_none()

        return contract

    def get_contracts_list(self, school_id: uuid.UUID, page: int = 1, page_size: int = 20,
                          filters: Optional[dict] = None) -> Tuple[List[dict], int]:
        """Get paginated list of contracts."""
        from solmaior_backend.db.models.core import Contract

        query = select(Contract).where(Contract.school_id == school_id)

        # Apply filters
        if filters:
            if filters.get('student_id'):
                query = query.where(Contract.student_id == filters['student_id'])
            if filters.get('guardian_id'):
                query = query.where(Contract.guardian_id == filters['guardian_id'])
            if filters.get('plan_type'):
                query = query.where(Contract.plan_type == filters['plan_type'])
            if filters.get('status'):
                query = query.where(Contract.status == filters['status'])
            if filters.get('date_from'):
                query = query.where(Contract.start_date >= filters['date_from'])
            if filters.get('date_to'):
                query = query.where(Contract.start_date <= filters['date_to'])

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Contract.created_at))
        query = query.offset((page - 1) * page_size).limit(page_size)

        contracts = self.db.execute(query).scalars().all()

        return contracts, total

    def search_contracts(self, search_request: ContractSearchRequest, 
                        school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search contracts with advanced filters."""
        from solmaior_backend.db.models.core import Contract, Student, Guardian, User

        # Build query with joins for search
        query = select(Contract).where(Contract.school_id == school_id)

        # Text search across related fields
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.join(Student).join(User, Student.user_id == User.id).join(Guardian).join(User, Guardian.user_id == User.id)
            query = query.where(
                or_(
                    Contract.contract_number.ilike(search_term),
                    Contract.notes.ilike(search_term),
                    User.name.ilike(search_term),
                    User.email.ilike(search_term)
                )
            )

        # Apply filters
        if search_request.student_id:
            query = query.where(Contract.student_id == search_request.student_id)
        if search_request.guardian_id:
            query = query.where(Contract.guardian_id == search_request.guardian_id)
        if search_request.plan_type:
            query = query.where(Contract.plan_type == search_request.plan_type)
        if search_request.status:
            query = query.where(Contract.status == search_request.status)
        if search_request.date_from:
            query = query.where(Contract.start_date >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Contract.start_date <= search_request.date_to)

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Contract.created_at))
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        contracts = self.db.execute(query).scalars().all()

        return contracts, total

    def get_contract_with_details(self, contract_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get contract with related entities."""
        from solmaior_backend.db.models.core import Contract, Student, Guardian, Invoice, Payment, User

        contract = self.db.execute(
            select(Contract).where(
                and_(Contract.id == contract_id, Contract.school_id == school_id)
            )
        ).scalar_one_or_none()

        if not contract:
            return None

        # Get related entities
        student = self.db.execute(
            select(Student, User).join(User).where(Student.id == contract.student_id)
        ).first()

        guardian = self.db.execute(
            select(Guardian, User).join(User).where(Guardian.id == contract.guardian_id)
        ).first()

        invoices = self.db.execute(
            select(Invoice).where(Invoice.contract_id == contract.id)
            .order_by(desc(Invoice.created_at))
        ).scalars().all()

        payments = self.db.execute(
            select(Payment).join(Invoice).where(Invoice.contract_id == contract.id)
            .order_by(desc(Payment.created_at))
        ).scalars().all()

        # Build response
        result = {
            **contract.__dict__,
            'student': {
                'id': student[0].id,
                'name': student[1].name,
                'email': student[1].email
            } if student else None,
            'guardian': {
                'id': guardian[0].id,
                'name': guardian[1].name,
                'email': guardian[1].email
            } if guardian else None,
            'invoices': [inv.__dict__ for inv in invoices],
            'payments': [pay.__dict__ for pay in payments]
        }

        return result

    def activate_contract(self, contract_id: uuid.UUID) -> Optional[dict]:
        """Activate a contract."""
        contract = self.update_contract(contract_id, {
            'status': 'active',
            'terms_accepted': True,
            'terms_accepted_at': datetime.utcnow()
        })

        return contract

    def suspend_contract(self, contract_id: uuid.UUID, reason: Optional[str] = None) -> Optional[dict]:
        """Suspend a contract."""
        update_data = {'status': 'suspended'}
        if reason:
            update_data['cancellation_reason'] = reason

        contract = self.update_contract(contract_id, update_data)

        return contract

    def cancel_contract(self, contract_id: uuid.UUID, reason: str) -> Optional[dict]:
        """Cancel a contract."""
        contract = self.update_contract(contract_id, {
            'status': 'cancelled',
            'cancellation_reason': reason,
            'cancellation_date': date.today(),
            'auto_renew': False
        })

        return contract

    def get_expiring_contracts(self, school_id: uuid.UUID, days: int = 30) -> List[dict]:
        """Get contracts expiring within specified days."""
        from solmaior_backend.db.models.core import Contract

        expiry_date = date.today() + timedelta(days=days)

        contracts = self.db.execute(
            select(Contract).where(
                and_(
                    Contract.school_id == school_id,
                    Contract.end_date <= expiry_date,
                    Contract.end_date >= date.today(),
                    Contract.status == 'active',
                    Contract.auto_renew == False
                )
            ).order_by(Contract.end_date)
        ).scalars().all()

        return contracts

    def get_contracts_stats(self, school_id: uuid.UUID) -> dict:
        """Get contract statistics."""
        from solmaior_backend.db.models.core import Contract

        # Total contracts
        total_contracts = self.db.execute(
            select(func.count(Contract.id)).where(Contract.school_id == school_id)
        ).scalar()

        # Active contracts
        active_contracts = self.db.execute(
            select(func.count(Contract.id)).where(
                and_(Contract.school_id == school_id, Contract.status == 'active')
            )
        ).scalar()

        # Average contract value
        avg_value = self.db.execute(
            select(func.avg(Contract.monthly_amount)).where(
                and_(Contract.school_id == school_id, Contract.status == 'active')
            )
        ).scalar() or Decimal('0.00')

        # Monthly recurring revenue
        monthly_revenue = self.db.execute(
            select(func.sum(Contract.monthly_amount)).where(
                and_(Contract.school_id == school_id, Contract.status == 'active')
            )
        ).scalar() or Decimal('0.00')

        return {
            'total_contracts': total_contracts,
            'active_contracts': active_contracts,
            'average_contract_value': avg_value,
            'monthly_revenue': monthly_revenue
        }

    def _generate_contract_number(self, school_id: uuid.UUID) -> str:
        """Generate unique contract number."""
        from solmaior_backend.db.models.core import Contract

        year = date.today().year
        prefix = f"CTR{year}"

        # Get next sequence number
        last_contract = self.db.execute(
            select(Contract).where(
                and_(
                    Contract.school_id == school_id,
                    Contract.contract_number.like(f"{prefix}%")
                )
            ).order_by(desc(Contract.contract_number))
        ).first()

        if last_contract:
            last_number = last_contract.contract_number.replace(prefix, "")
            sequence = int(last_number) + 1
        else:
            sequence = 1

        return f"{prefix}{sequence:06d}"


class InvoiceService:
    """Service for invoice management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_invoice(self, invoice_data: InvoiceCreate, school_id: uuid.UUID) -> dict:
        """Create a new invoice."""
        from solmaior_backend.db.models.core import Invoice, Contract

        # Validate contract exists
        contract = self.db.execute(
            select(Contract).where(
                and_(Contract.id == invoice_data.contract_id, Contract.school_id == school_id)
            )
        ).scalar_one_or_none()
        
        if not contract:
            raise ValueError("Contract not found")

        # Generate invoice number
        invoice_number = self._generate_invoice_number(school_id)

        # Create invoice
        invoice = Invoice(
            id=uuid.uuid4(),
            school_id=school_id,
            invoice_number=invoice_number,
            **invoice_data.dict()
        )

        self.db.add(invoice)
        self.db.commit()
        self.db.refresh(invoice)

        return invoice

    def update_invoice(self, invoice_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update invoice information."""
        from solmaior_backend.db.models.core import Invoice

        invoice = self.db.execute(
            select(Invoice).where(Invoice.id == invoice_id)
        ).scalar_one_or_none()

        if not invoice:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(invoice, field):
                setattr(invoice, field, value)

        self.db.commit()
        self.db.refresh(invoice)

        return invoice

    def get_invoice_by_id(self, invoice_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get invoice by ID with tenant validation."""
        from solmaior_backend.db.models.core import Invoice

        invoice = self.db.execute(
            select(Invoice).where(
                and_(Invoice.id == invoice_id, Invoice.school_id == school_id)
            )
        ).scalar_one_or_none()

        return invoice

    def get_invoices_list(self, school_id: uuid.UUID, page: int = 1, page_size: int = 20,
                         filters: Optional[dict] = None) -> Tuple[List[dict], int]:
        """Get paginated list of invoices."""
        from solmaior_backend.db.models.core import Invoice

        query = select(Invoice).where(Invoice.school_id == school_id)

        # Apply filters
        if filters:
            if filters.get('contract_id'):
                query = query.where(Invoice.contract_id == filters['contract_id'])
            if filters.get('status'):
                query = query.where(Invoice.status == filters['status'])
            if filters.get('date_from'):
                query = query.where(Invoice.issue_date >= filters['date_from'])
            if filters.get('date_to'):
                query = query.where(Invoice.issue_date <= filters['date_to'])
            if filters.get('overdue_only'):
                query = query.where(
                    and_(
                        Invoice.due_date < date.today(),
                        Invoice.status.in_(['pending', 'sent'])
                    )
                )

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Invoice.issue_date))
        query = query.offset((page - 1) * page_size).limit(page_size)

        invoices = self.db.execute(query).scalars().all()

        return invoices, total

    def search_invoices(self, search_request: InvoiceSearchRequest,
                       school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search invoices with advanced filters."""
        from solmaior_backend.db.models.core import Invoice, Contract

        query = select(Invoice).where(Invoice.school_id == school_id)

        # Apply filters
        if search_request.contract_id:
            query = query.where(Invoice.contract_id == search_request.contract_id)
        if search_request.status:
            query = query.where(Invoice.status == search_request.status)
        if search_request.date_from:
            query = query.where(Invoice.issue_date >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Invoice.issue_date <= search_request.date_to)
        if search_request.due_from:
            query = query.where(Invoice.due_date >= search_request.due_from)
        if search_request.due_to:
            query = query.where(Invoice.due_date <= search_request.due_to)
        if search_request.overdue_only:
            query = query.where(
                and_(
                    Invoice.due_date < date.today(),
                    Invoice.status.in_(['pending', 'sent'])
                )
            )

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Invoice.issue_date))
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        invoices = self.db.execute(query).scalars().all()

        return invoices, total

    def get_invoice_with_details(self, invoice_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get invoice with related entities."""
        from solmaior_backend.db.models.core import Invoice, Contract, Payment, Student, Guardian, User

        invoice = self.db.execute(
            select(Invoice).where(
                and_(Invoice.id == invoice_id, Invoice.school_id == school_id)
            )
        ).scalar_one_or_none()

        if not invoice:
            return None

        # Get related entities
        contract = self.db.execute(
            select(Contract, Student, User).join(Student).join(User)
            .where(Contract.id == invoice.contract_id)
        ).first()

        payments = self.db.execute(
            select(Payment).where(Payment.invoice_id == invoice.id)
            .order_by(desc(Payment.created_at))
        ).scalars().all()

        # Build response
        result = {
            **invoice.__dict__,
            'contract': {
                'id': contract[0].id,
                'contract_number': contract[0].contract_number,
                'student': {
                    'id': contract[1].id,
                    'name': contract[2].name,
                    'email': contract[2].email
                }
            } if contract else None,
            'payments': [pay.__dict__ for pay in payments]
        }

        return result

    def send_invoice(self, invoice_id: uuid.UUID) -> Optional[dict]:
        """Mark invoice as sent."""
        invoice = self.update_invoice(invoice_id, {
            'status': 'sent',
            'sent_at': datetime.utcnow()
        })

        return invoice

    def mark_as_paid(self, invoice_id: uuid.UUID) -> Optional[dict]:
        """Mark invoice as paid."""
        invoice = self.update_invoice(invoice_id, {
            'status': 'paid'
        })

        return invoice

    def mark_as_overdue(self, invoice_id: uuid.UUID) -> Optional[dict]:
        """Mark invoice as overdue."""
        invoice = self.update_invoice(invoice_id, {
            'status': 'overdue'
        })

        return invoice

    def cancel_invoice(self, invoice_id: uuid.UUID) -> Optional[dict]:
        """Cancel an invoice."""
        invoice = self.update_invoice(invoice_id, {
            'status': 'cancelled'
        })

        return invoice

    def get_overdue_invoices(self, school_id: uuid.UUID) -> List[dict]:
        """Get all overdue invoices."""
        from solmaior_backend.db.models.core import Invoice

        invoices = self.db.execute(
            select(Invoice).where(
                and_(
                    Invoice.school_id == school_id,
                    Invoice.due_date < date.today(),
                    Invoice.status.in_(['pending', 'sent'])
                )
            ).order_by(Invoice.due_date)
        ).scalars().all()

        return invoices

    def bulk_generate_invoices(self, bulk_request: BulkInvoiceGenerate,
                              school_id: uuid.UUID) -> List[dict]:
        """Generate invoices for multiple contracts."""
        from solmaior_backend.db.models.core import Contract, Invoice

        generated_invoices = []

        # Parse billing period
        try:
            year, month = map(int, bulk_request.billing_period.split('-'))
            period_start = date(year, month, 1)
            
            # Calculate period end (last day of month)
            if month == 12:
                period_end = date(year + 1, 1, 1) - timedelta(days=1)
            else:
                period_end = date(year, month + 1, 1) - timedelta(days=1)
        except ValueError:
            raise ValueError("Invalid billing period format. Use YYYY-MM")

        # Get contracts
        contracts = self.db.execute(
            select(Contract).where(
                and_(
                    Contract.id.in_(bulk_request.contract_ids),
                    Contract.school_id == school_id,
                    Contract.status == 'active'
                )
            )
        ).scalars().all()

        for contract in contracts:
            # Check if invoice already exists for this period
            existing = self.db.execute(
                select(Invoice).where(
                    and_(
                        Invoice.contract_id == contract.id,
                        Invoice.period_start == period_start,
                        Invoice.period_end == period_end
                    )
                )
            ).first()

            if existing:
                continue  # Skip if invoice already exists

            # Create invoice
            invoice_data = InvoiceCreate(
                contract_id=contract.id,
                invoice_number="",  # Will be generated
                issue_date=date.today(),
                due_date=date.today() + timedelta(days=bulk_request.due_days),
                period_start=period_start,
                period_end=period_end,
                amount=contract.monthly_amount,
                total_amount=contract.monthly_amount,
                description=bulk_request.description or f"Mensalidade {bulk_request.billing_period}"
            )

            invoice = self.create_invoice(invoice_data, school_id)
            generated_invoices.append(invoice)

        return generated_invoices

    def get_invoice_stats(self, school_id: uuid.UUID) -> dict:
        """Get invoice statistics."""
        from solmaior_backend.db.models.core import Invoice

        # Total invoices
        total_invoices = self.db.execute(
            select(func.count(Invoice.id)).where(Invoice.school_id == school_id)
        ).scalar()

        # Paid invoices
        paid_invoices = self.db.execute(
            select(func.count(Invoice.id)).where(
                and_(Invoice.school_id == school_id, Invoice.status == 'paid')
            )
        ).scalar()

        # Overdue invoices
        overdue_invoices = self.db.execute(
            select(func.count(Invoice.id)).where(
                and_(
                    Invoice.school_id == school_id,
                    Invoice.due_date < date.today(),
                    Invoice.status.in_(['pending', 'sent'])
                )
            )
        ).scalar()

        # Pending amount
        pending_amount = self.db.execute(
            select(func.sum(Invoice.total)).where(
                and_(
                    Invoice.school_id == school_id,
                    Invoice.status.in_(['pending', 'sent'])
                )
            )
        ).scalar() or Decimal('0.00')

        # Overdue amount
        overdue_amount = self.db.execute(
            select(func.sum(Invoice.total)).where(
                and_(
                    Invoice.school_id == school_id,
                    Invoice.due_date < date.today(),
                    Invoice.status.in_(['pending', 'sent'])
                )
            )
        ).scalar() or Decimal('0.00')

        return {
            'total_invoices': total_invoices,
            'paid_invoices': paid_invoices,
            'overdue_invoices': overdue_invoices,
            'pending_amount': pending_amount,
            'overdue_amount': overdue_amount
        }

    def _generate_invoice_number(self, school_id: uuid.UUID) -> str:
        """Generate unique invoice number."""
        from solmaior_backend.db.models.core import Invoice

        year_month = date.today().strftime("%Y%m")
        prefix = f"INV{year_month}"

        # Get next sequence number
        last_invoice = self.db.execute(
            select(Invoice).where(
                and_(
                    Invoice.school_id == school_id,
                    Invoice.invoice_number.like(f"{prefix}%")
                )
            ).order_by(desc(Invoice.invoice_number))
        ).first()

        if last_invoice:
            last_number = last_invoice.invoice_number.replace(prefix, "")
            sequence = int(last_number) + 1
        else:
            sequence = 1

        return f"{prefix}{sequence:06d}"


class PaymentService:
    """Service for payment management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_payment(self, payment_data: PaymentCreate, school_id: uuid.UUID) -> dict:
        """Create a new payment."""
        from solmaior_backend.db.models.core import Payment, Invoice

        # Validate invoice exists
        invoice = self.db.execute(
            select(Invoice).where(
                and_(Invoice.id == payment_data.invoice_id, Invoice.school_id == school_id)
            )
        ).scalar_one_or_none()
        
        if not invoice:
            raise ValueError("Invoice not found")

        # Create payment
        payment = Payment(
            id=uuid.uuid4(),
            school_id=school_id,
            **payment_data.dict()
        )

        self.db.add(payment)
        self.db.commit()
        self.db.refresh(payment)

        # Update invoice status if fully paid
        self._update_invoice_payment_status(invoice.id)

        return payment

    def update_payment(self, payment_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update payment information."""
        from solmaior_backend.db.models.core import Payment

        payment = self.db.execute(
            select(Payment).where(Payment.id == payment_id)
        ).scalar_one_or_none()

        if not payment:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(payment, field):
                setattr(payment, field, value)

        self.db.commit()
        self.db.refresh(payment)

        # Update invoice status
        self._update_invoice_payment_status(payment.invoice_id)

        return payment

    def get_payment_by_id(self, payment_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get payment by ID with tenant validation."""
        from solmaior_backend.db.models.core import Payment

        payment = self.db.execute(
            select(Payment).where(
                and_(Payment.id == payment_id, Payment.school_id == school_id)
            )
        ).scalar_one_or_none()

        return payment

    def get_payments_list(self, school_id: uuid.UUID, page: int = 1, page_size: int = 20,
                          filters: Optional[dict] = None) -> Tuple[List[dict], int]:
        """Get paginated list of payments."""
        from solmaior_backend.db.models.core import Payment

        query = select(Payment).where(Payment.school_id == school_id)

        # Apply filters
        if filters:
            if filters.get('invoice_id'):
                query = query.where(Payment.invoice_id == filters['invoice_id'])
            if filters.get('contract_id'):
                query = query.join(Invoice).where(Invoice.contract_id == filters['contract_id'])
            if filters.get('payment_method'):
                query = query.where(Payment.payment_method == filters['payment_method'])
            if filters.get('status'):
                query = query.where(Payment.status == filters['status'])
            if filters.get('date_from'):
                query = query.where(Payment.payment_date >= filters['date_from'])
            if filters.get('date_to'):
                query = query.where(Payment.payment_date <= filters['date_to'])

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Payment.payment_date))
        query = query.offset((page - 1) * page_size).limit(page_size)

        payments = self.db.execute(query).scalars().all()

        return payments, total

    def search_payments(self, search_request: PaymentSearchRequest,
                       school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search payments with advanced filters."""
        from solmaior_backend.db.models.core import Payment, Invoice

        query = select(Payment).where(Payment.school_id == school_id)

        # Apply filters
        if search_request.invoice_id:
            query = query.where(Payment.invoice_id == search_request.invoice_id)
        if search_request.contract_id:
            query = query.join(Invoice).where(Invoice.contract_id == search_request.contract_id)
        if search_request.payment_method:
            query = query.where(Payment.payment_method == search_request.payment_method)
        if search_request.status:
            query = query.where(Payment.status == search_request.status)
        if search_request.date_from:
            query = query.where(Payment.payment_date >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Payment.payment_date <= search_request.date_to)

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Payment.payment_date))
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        payments = self.db.execute(query).scalars().all()

        return payments, total

    def get_payment_with_details(self, payment_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get payment with related entities."""
        from solmaior_backend.db.models.core import Payment, Invoice, Contract, Student, Guardian, User

        payment = self.db.execute(
            select(Payment).where(
                and_(Payment.id == payment_id, Payment.school_id == school_id)
            )
        ).scalar_one_or_none()

        if not payment:
            return None

        # Get related entities
        invoice = self.db.execute(
            select(Invoice, Contract, Student, User).join(Contract).join(Student).join(User)
            .where(Invoice.id == payment.invoice_id)
        ).first()

        # Build response
        result = {
            **payment.__dict__,
            'invoice': {
                'id': invoice[0].id,
                'invoice_number': invoice[0].invoice_number,
                'contract': {
                    'id': invoice[1].id,
                    'contract_number': invoice[1].contract_number,
                    'student': {
                        'id': invoice[2].id,
                        'name': invoice[3].name,
                        'email': invoice[3].email
                    }
                }
            } if invoice else None
        }

        return result

    def process_payment(self, processing_request: PaymentProcessingRequest,
                       school_id: uuid.UUID) -> dict:
        """Process a payment."""
        from solmaior_backend.db.models.core import Invoice

        # Get invoice
        invoice = self.db.execute(
            select(Invoice).where(
                and_(Invoice.id == processing_request.invoice_id, Invoice.school_id == school_id)
            )
        ).scalar_one_or_none()

        if not invoice:
            raise ValueError("Invoice not found")

        # Determine payment amount
        payment_amount = processing_request.amount or invoice.total_amount

        # Create payment
        payment_data = PaymentCreate(
            invoice_id=processing_request.invoice_id,
            amount=payment_amount,
            payment_method=processing_request.payment_method,
            payment_date=date.today(),
            status='completed',
            transaction_id=processing_request.transaction_id,
            gateway=processing_request.gateway,
            notes=processing_request.notes,
            processed_at=datetime.utcnow(),
            confirmed_at=datetime.utcnow()
        )

        payment = self.create_payment(payment_data, school_id)

        return payment

    def refund_payment(self, payment_id: uuid.UUID, refund_amount: Decimal,
                      reason: str) -> Optional[dict]:
        """Refund a payment."""
        from solmaior_backend.db.models.core import Payment

        payment = self.db.execute(
            select(Payment).where(Payment.id == payment_id)
        ).scalar_one_or_none()

        if not payment:
            return None

        if payment.status != 'completed':
            raise ValueError("Only completed payments can be refunded")

        if refund_amount > payment.amount:
            raise ValueError("Refund amount cannot exceed payment amount")

        # Update payment
        updated_payment = self.update_payment(payment_id, {
            'status': 'refunded',
            'notes': f"Refunded: {reason}. Original: {payment.notes or ''}"
        })

        return updated_payment

    def get_payments_by_invoice(self, invoice_id: uuid.UUID) -> List[dict]:
        """Get all payments for an invoice."""
        from solmaior_backend.db.models.core import Payment

        payments = self.db.execute(
            select(Payment).where(Payment.invoice_id == invoice_id)
            .order_by(desc(Payment.created_at))
        ).scalars().all()

        return payments

    def get_payment_stats(self, school_id: uuid.UUID) -> dict:
        """Get payment statistics."""
        from solmaior_backend.db.models.core import Payment

        # Total payments amount
        total_payments = self.db.execute(
            select(func.sum(Payment.amount)).where(
                and_(Payment.school_id == school_id, Payment.status == 'completed')
            )
        ).scalar() or Decimal('0.00')

        return {
            'total_payments': total_payments
        }

    def _update_invoice_payment_status(self, invoice_id: uuid.UUID) -> None:
        """Update invoice status based on payments."""
        from solmaior_backend.db.models.core import Invoice, Payment

        # Get total paid amount
        total_paid = self.db.execute(
            select(func.sum(Payment.amount)).where(
                and_(Payment.invoice_id == invoice_id, Payment.status == 'completed')
            )
        ).scalar() or Decimal('0.00')

        # Get invoice
        invoice = self.db.execute(
            select(Invoice).where(Invoice.id == invoice_id)
        ).scalar_one_or_none()

        if not invoice:
            return

        # Update status based on payment
        if total_paid >= invoice.total_amount:
            invoice.status = 'paid'
        elif total_paid > 0:
            invoice.status = 'sent'  # Partially paid
        # Keep existing status if no payments

        self.db.commit()


class RenewalService:
    """Service for contract renewal operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_renewal(self, renewal_data: RenewalCreate, school_id: uuid.UUID) -> dict:
        """Create a new renewal."""
        from solmaior_backend.db.models.core import Renewal, Contract

        # Validate contract exists
        contract = self.db.execute(
            select(Contract).where(
                and_(Contract.id == renewal_data.contract_id, Contract.school_id == school_id)
            )
        ).scalar_one_or_none()
        
        if not contract:
            raise ValueError("Contract not found")

        # Create renewal
        renewal = Renewal(
            id=uuid.uuid4(),
            school_id=school_id,
            **renewal_data.dict()
        )

        self.db.add(renewal)
        self.db.commit()
        self.db.refresh(renewal)

        return renewal

    def update_renewal(self, renewal_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update renewal information."""
        from solmaior_backend.db.models.core import Renewal

        renewal = self.db.execute(
            select(Renewal).where(Renewal.id == renewal_id)
        ).scalar_one_or_none()

        if not renewal:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(renewal, field):
                setattr(renewal, field, value)

        self.db.commit()
        self.db.refresh(renewal)

        return renewal

    def get_renewal_by_id(self, renewal_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get renewal by ID with tenant validation."""
        from solmaior_backend.db.models.core import Renewal

        renewal = self.db.execute(
            select(Renewal).where(
                and_(Renewal.id == renewal_id, Renewal.school_id == school_id)
            )
        ).scalar_one_or_none()

        return renewal

    def get_renewals_list(self, school_id: uuid.UUID, page: int = 1, page_size: int = 20,
                         filters: Optional[dict] = None) -> Tuple[List[dict], int]:
        """Get paginated list of renewals."""
        from solmaior_backend.db.models.core import Renewal

        query = select(Renewal).where(Renewal.school_id == school_id)

        # Apply filters
        if filters:
            if filters.get('contract_id'):
                query = query.where(Renewal.contract_id == filters['contract_id'])
            if filters.get('renewal_type'):
                query = query.where(Renewal.renewal_type == filters['renewal_type'])
            if filters.get('status'):
                query = query.where(Renewal.status == filters['status'])

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Renewal.created_at))
        query = query.offset((page - 1) * page_size).limit(page_size)

        renewals = self.db.execute(query).scalars().all()

        return renewals, total

    def get_renewal_with_details(self, renewal_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get renewal with related entities."""
        from solmaior_backend.db.models.core import Renewal, Contract, User

        renewal = self.db.execute(
            select(Renewal).where(
                and_(Renewal.id == renewal_id, Renewal.school_id == school_id)
            )
        ).scalar_one_or_none()

        if not renewal:
            return None

        # Get related entities
        contract = self.db.execute(
            select(Contract).where(Contract.id == renewal.contract_id)
        ).scalar_one_or_none()

        approved_by_user = None
        if renewal.approved_by:
            approved_by_user = self.db.execute(
                select(User).where(User.id == renewal.approved_by)
            ).scalar_one_or_none()

        # Build response
        result = {
            **renewal.__dict__,
            'contract': {
                'id': contract.id,
                'contract_number': contract.contract_number
            } if contract else None,
            'approved_by_user': {
                'id': approved_by_user.id,
                'name': approved_by_user.name,
                'email': approved_by_user.email
            } if approved_by_user else None
        }

        return result

    def approve_renewal(self, renewal_id: uuid.UUID, approved_by: uuid.UUID) -> Optional[dict]:
        """Approve a renewal."""
        renewal = self.update_renewal(renewal_id, {
            'status': 'approved',
            'approved_by': approved_by
        })

        return renewal

    def process_renewal(self, renewal_id: uuid.UUID) -> Optional[dict]:
        """Process a renewal (apply changes to contract)."""
        from solmaior_backend.db.models.core import Renewal, Contract

        renewal = self.db.execute(
            select(Renewal).where(Renewal.id == renewal_id)
        ).scalar_one_or_none()

        if not renewal or renewal.status != 'approved':
            raise ValueError("Renewal must be approved before processing")

        # Get contract
        contract = self.db.execute(
            select(Contract).where(Contract.id == renewal.contract_id)
        ).scalar_one_or_none()

        if not contract:
            raise ValueError("Contract not found")

        # Apply renewal changes to contract
        contract_updates = {}
        if renewal.new_plan_type:
            contract_updates['plan_type'] = renewal.new_plan_type
        if renewal.new_monthly_amount:
            contract_updates['monthly_amount'] = renewal.new_monthly_amount
        if renewal.new_lessons_per_month:
            contract_updates['lessons_per_month'] = renewal.new_lessons_per_month
        if renewal.new_billing_cycle:
            contract_updates['billing_cycle'] = renewal.new_billing_cycle
        if renewal.new_end_date:
            contract_updates['end_date'] = renewal.new_end_date

        # Update contract
        for field, value in contract_updates.items():
            setattr(contract, field, value)

        # Update renewal status
        renewal.status = 'processed'
        renewal.processed_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(renewal)

        return renewal

    def cancel_renewal(self, renewal_id: uuid.UUID) -> Optional[dict]:
        """Cancel a renewal."""
        renewal = self.update_renewal(renewal_id, {
            'status': 'cancelled'
        })

        return renewal

    def get_pending_renewals(self, school_id: uuid.UUID) -> List[dict]:
        """Get all pending renewals."""
        from solmaior_backend.db.models.core import Renewal

        renewals = self.db.execute(
            select(Renewal).where(
                and_(Renewal.school_id == school_id, Renewal.status == 'pending')
            ).order_by(Renewal.effective_date)
        ).scalars().all()

        return renewals

    def get_renewals_by_contract(self, contract_id: uuid.UUID) -> List[dict]:
        """Get all renewals for a contract."""
        from solmaior_backend.db.models.core import Renewal

        renewals = self.db.execute(
            select(Renewal).where(Renewal.contract_id == contract_id)
            .order_by(desc(Renewal.created_at))
        ).scalars().all()

        return renewals


class PaymentCombinedService:
    """Combined payment service for statistics and analytics."""

    def __init__(self, db: Session):
        self.db = db

    def get_payment_stats(self, school_id: uuid.UUID) -> dict:
        """Get comprehensive payment statistics."""
        # Contract stats
        contract_stats = ContractService(self.db).get_contracts_stats(school_id)
        
        # Invoice stats
        invoice_stats = InvoiceService(self.db).get_invoice_stats(school_id)
        
        # Payment stats
        payment_stats = PaymentService(self.db).get_payment_stats(school_id)

        return {
            **contract_stats,
            **invoice_stats,
            **payment_stats
        }

    def get_contract_payment_summary(self, contract_id: uuid.UUID, school_id: uuid.UUID) -> dict:
        """Get payment summary for a specific contract."""
        from solmaior_backend.db.models.core import Contract, Invoice, Payment

        # Validate contract exists
        contract = self.db.execute(
            select(Contract).where(
                and_(Contract.id == contract_id, Contract.school_id == school_id)
            )
        ).scalar_one_or_none()

        if not contract:
            raise ValueError("Contract not found")

        # Get invoices
        invoices = self.db.execute(
            select(Invoice).where(Invoice.contract_id == contract_id)
        ).scalars().all()

        # Get payments
        payments = self.db.execute(
            select(Payment).join(Invoice).where(Invoice.contract_id == contract_id)
        ).scalars().all()

        # Calculate totals
        total_billed = sum(inv.total_amount for inv in invoices)
        total_paid = sum(pay.amount for pay in payments if pay.status == 'completed')
        balance_due = total_billed - total_paid

        # Get dates
        last_payment_date = max([pay.payment_date for pay in payments]) if payments else None
        next_due_date = min([inv.due_date for inv in invoices if inv.status in ['pending', 'sent']]) if invoices else None

        # Calculate overdue days
        overdue_days = 0
        if next_due_date and next_due_date < date.today():
            overdue_days = (date.today() - next_due_date).days

        # Determine payment status
        if balance_due <= 0:
            payment_status = 'paid'
        elif overdue_days > 0:
            payment_status = 'overdue'
        else:
            payment_status = 'pending'

        return {
            'contract_id': contract_id,
            'total_billed': total_billed,
            'total_paid': total_paid,
            'balance_due': balance_due,
            'last_payment_date': last_payment_date,
            'next_due_date': next_due_date,
            'payment_status': payment_status,
            'overdue_days': overdue_days
        }
