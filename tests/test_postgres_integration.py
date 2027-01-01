"""PostgreSQL-backed migration and workflow test used by GitHub Actions."""

from __future__ import annotations

import os
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from duck_code_academy.models import AdminUser, Course
from duck_code_academy.security import hash_password
from duck_code_academy.services.billing import (
    billing_balance,
    confirm_payment,
    create_billing_record,
    record_payment,
)
from duck_code_academy.services.registrations import submit_registration

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL, reason="requires TEST_DATABASE_URL with PostgreSQL"
)


def test_postgres_schema_registration_and_manual_payment_confirmation():
    assert TEST_DATABASE_URL is not None
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    inspector = inspect(engine)
    admin_columns = {item["name"] for item in inspector.get_columns("admin_users")}
    assert {"failed_login_attempts", "locked_until", "password_hash"} <= admin_columns

    suffix = uuid4().hex[:12]
    with factory.begin() as session:
        admin = AdminUser(
            username=f"integration-{suffix}",
            full_name="Integration Administrator",
            password_hash=hash_password("Postgres-integration-password-91!"),
        )
        course = Course(
            title=f"Integration course {suffix}",
            slug=f"integration-course-{suffix}",
            status="published",
        )
        session.add_all([admin, course])
        session.flush()
        registration = submit_registration(
            session,
            student_name="Integration Student",
            email=f"integration-{suffix}@example.test",
            phone="0000000000",
            course_id=course.id,
        )
        bill = create_billing_record(
            session,
            admin.id,
            registration.id,
            date.today().replace(day=1),
            Decimal("10000.00"),
        )
        payment = record_payment(
            session,
            admin.id,
            bill.id,
            Decimal("3500.00"),
            "bank_transfer",
        )
        assert payment.status == "pending"
        assert billing_balance(session, bill.id) == Decimal("10000.00")
        confirm_payment(session, admin.id, payment.id)
        assert payment.status == "confirmed"
        assert billing_balance(session, bill.id) == Decimal("6500.00")
    engine.dispose()
