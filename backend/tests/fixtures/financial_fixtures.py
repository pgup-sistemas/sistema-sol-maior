"""Fixtures for financial models (Phase 1)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
import uuid

import pytest

from solmaior_backend.db.models.core import (
    School,
    Student,
    Contract,
    Course,
    Teacher,
    User,
    Guardian,
    PaymentPlan,
    Subscription,
    Invoice,
    InvoiceItem,
    WaitlistEntry,
    EnrollmentRenewal,
)
from solmaior_backend.extensions import db


@pytest.fixture
def user(school: School) -> User:
    """Create a test user."""
    user = User(
        school_id=school.id,
        email=f"user-{uuid.uuid4().hex[:8]}@test.com",
        name="Test User",
        password_hash="hashed_password",
        role="admin",
        is_active=True,
    )
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def guardian(school: School, user: User) -> Guardian:
    """Create a test guardian."""
    guardian = Guardian(
        school_id=school.id,
        user_id=user.id,
        name="Test Guardian",
        relationship="father",
        cpf=f"{uuid.uuid4().hex[:11]}",
        phone="11999999999",
    )
    db.session.add(guardian)
    db.session.commit()
    return guardian


@pytest.fixture
def teacher(school: School, user: User) -> Teacher:
    """Create a test teacher."""
    teacher = Teacher(
        school_id=school.id,
        user_id=user.id,
        specialization="Piano",
        bio="Test teacher bio",
    )
    db.session.add(teacher)
    db.session.commit()
    return teacher


@pytest.fixture
def course(school: School) -> Course:
    """Create a test course."""
    course = Course(
        school_id=school.id,
        name="Piano Course",
        instrument="Piano",
        level="beginner",
        description="Test piano course",
        monthly_price=Decimal("299.90"),
        is_active=True,
    )
    db.session.add(course)
    db.session.commit()
    return course


@pytest.fixture
def student(school: School, course: Course, guardian: Guardian) -> Student:
    """Create a test student."""
    student = Student(
        school_id=school.id,
        name="Test Student",
        date_of_birth=date(2010, 1, 1),
        status="active",
    )
    db.session.add(student)
    db.session.commit()
    return student


@pytest.fixture
def contract(school: School, student: Student, course: Course) -> Contract:
    """Create a test contract."""
    contract = Contract(
        school_id=school.id,
        student_id=student.id,
        course_id=course.id,
        contract_number=f"CTR-{uuid.uuid4().hex[:8]}",
        start_date=date.today(),
        monthly_amount=Decimal("299.90"),
        status="active",
    )
    db.session.add(contract)
    db.session.commit()
    return contract


@pytest.fixture
def payment_plan(school: School) -> PaymentPlan:
    """Create a test payment plan."""
    plan = PaymentPlan(
        school_id=school.id,
        name="Basic Monthly Plan",
        billing_cycle="monthly",
        amount=Decimal("299.90"),
        setup_fee=Decimal("50.00"),
        is_active=True,
    )
    db.session.add(plan)
    db.session.commit()
    return plan


@pytest.fixture
def subscription(
    school: School,
    student: Student,
    contract: Contract,
    payment_plan: PaymentPlan,
) -> Subscription:
    """Create a test subscription."""
    subscription = Subscription(
        school_id=school.id,
        student_id=student.id,
        contract_id=contract.id,
        plan_id=payment_plan.id,
        status="pending",
        billing_cycle="monthly",
        amount=Decimal("299.90"),
        start_date=date.today(),
        next_billing_date=date.today() + timedelta(days=30),
        auto_renew=True,
    )
    db.session.add(subscription)
    db.session.commit()
    return subscription


@pytest.fixture
def invoice(school: School, student: Student) -> Invoice:
    """Create a test invoice."""
    invoice = Invoice(
        school_id=school.id,
        student_id=student.id,
        invoice_number=f"INV-2025-{uuid.uuid4().hex[:6].upper()}",
        issue_date=date.today(),
        due_date=date.today() + timedelta(days=15),
        subtotal=Decimal("299.90"),
        discount=Decimal("0.00"),
        taxes=Decimal("0.00"),
        total=Decimal("299.90"),
        status="draft",
    )
    db.session.add(invoice)
    db.session.commit()
    return invoice


@pytest.fixture
def invoice_item(invoice: Invoice) -> InvoiceItem:
    """Create a test invoice item."""
    item = InvoiceItem(
        invoice_id=invoice.id,
        description="Monthly tuition - Piano",
        quantity=1,
        unit_price=Decimal("299.90"),
        total=Decimal("299.90"),
    )
    db.session.add(item)
    db.session.commit()
    return item


@pytest.fixture
def waitlist_entry(school: School, student: Student, course: Course) -> WaitlistEntry:
    """Create a test waitlist entry."""
    entry = WaitlistEntry(
        school_id=school.id,
        student_id=student.id,
        course_id=course.id,
        status="waiting",
        priority=0,
        expires_at=datetime.utcnow() + timedelta(days=90),
    )
    db.session.add(entry)
    db.session.commit()
    return entry


@pytest.fixture
def enrollment_renewal(
    school: School,
    student: Student,
    course: Course,
    contract: Contract,
) -> EnrollmentRenewal:
    """Create a test enrollment renewal."""
    renewal = EnrollmentRenewal(
        school_id=school.id,
        student_id=student.id,
        course_id=course.id,
        previous_contract_id=contract.id,
        renewal_year=2026,
        renewal_period="2026-2027",
        status="pending",
        new_monthly_amount=Decimal("329.90"),
        discount_offered=Decimal("10.00"),
        early_bird_discount=True,
        expires_at=datetime.utcnow() + timedelta(days=60),
    )
    db.session.add(renewal)
    db.session.commit()
    return renewal
