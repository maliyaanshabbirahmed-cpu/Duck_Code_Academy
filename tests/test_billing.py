from datetime import date
from decimal import Decimal

from duck_code_academy.models import AdminUser, AuditLog, Course, Registration
from duck_code_academy.security import hash_password
from duck_code_academy.services.billing import (
    billing_balance,
    confirm_payment,
    create_billing_record,
    record_payment,
)


def _billing_fixture(session):
    admin = AdminUser(
        username="m.hassaan.shabbir",
        full_name="M.Hassaan Shabbir",
        password_hash=hash_password("Billing-test-password-with-42!"),
    )
    course = Course(title="Machine Learning", slug="machine-learning", status="published")
    session.add_all([admin, course])
    session.flush()
    registration = Registration(
        reference="DCA-TEST123456",
        student_name="Student Example",
        email="student@example.com",
        phone="03000000000",
        course_id=course.id,
    )
    session.add(registration)
    session.flush()
    bill = create_billing_record(
        session,
        admin.id,
        registration.id,
        date(2027, 1, 1),
        Decimal("10000.00"),
        date(2027, 1, 15),
    )
    return admin, bill


def test_payment_is_not_counted_until_admin_confirms(session):
    admin, bill = _billing_fixture(session)
    payment = record_payment(session, admin.id, bill.id, Decimal(3000), "cash")
    assert payment.status == "pending"
    assert billing_balance(session, bill.id) == Decimal("10000.00")
    confirm_payment(session, admin.id, payment.id)
    assert payment.status == "confirmed"
    assert payment.received_at is not None
    assert billing_balance(session, bill.id) == Decimal("7000.00")


def test_billing_and_payment_actions_are_audited(session):
    admin, bill = _billing_fixture(session)
    payment = record_payment(session, admin.id, bill.id, Decimal(1000), "bank_transfer")
    confirm_payment(session, admin.id, payment.id)
    actions = [row.action for row in session.query(AuditLog).all()]
    assert "billing.created" in actions
    assert "payment.recorded_pending" in actions
    assert "payment.confirmed" in actions
