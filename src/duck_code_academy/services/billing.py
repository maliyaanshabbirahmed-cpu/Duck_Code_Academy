from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from duck_code_academy.models import BillingRecord, Payment
from duck_code_academy.services.audit import record_action

PAYMENT_METHODS = {"cash", "bank_transfer", "jazzcash", "easypaisa"}


def create_billing_record(
    session: Session,
    admin_id: int,
    registration_id: int,
    billing_month: date,
    amount_due: Decimal,
    due_date: date | None = None,
    notes: str = "",
) -> BillingRecord:
    if billing_month.day != 1:
        billing_month = billing_month.replace(day=1)
    amount = Decimal(str(amount_due))
    if amount < 0:
        raise ValueError("Amount due cannot be negative.")
    record = BillingRecord(
        registration_id=registration_id,
        billing_month=billing_month,
        amount_due=amount,
        due_date=due_date,
        notes=notes.strip()[:4000],
        created_by=admin_id,
    )
    session.add(record)
    session.flush()
    record_action(session, admin_id, "billing.created", f"billing_record:{record.id}")
    return record


def record_payment(
    session: Session,
    admin_id: int,
    billing_record_id: int,
    amount: Decimal,
    method: str,
    *,
    external_reference: str = "",
    notes: str = "",
) -> Payment:
    amount = Decimal(str(amount))
    if amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")
    if method not in PAYMENT_METHODS:
        raise ValueError("Unsupported payment method.")
    if session.get(BillingRecord, billing_record_id) is None:
        raise ValueError("Billing record was not found.")
    payment = Payment(
        billing_record_id=billing_record_id,
        amount=amount,
        method=method,
        status="pending",
        external_reference=external_reference.strip()[:120],
        notes=notes.strip()[:4000],
        recorded_by=admin_id,
    )
    session.add(payment)
    session.flush()
    record_action(session, admin_id, "payment.recorded_pending", f"payment:{payment.id}")
    return payment


def confirm_payment(session: Session, admin_id: int, payment_id: int) -> Payment:
    payment = session.get(Payment, payment_id)
    if payment is None:
        raise ValueError("Payment was not found.")
    if payment.status != "pending":
        raise ValueError("Only pending payments can be confirmed.")
    payment.status = "confirmed"
    payment.received_at = datetime.now(UTC)
    record_action(session, admin_id, "payment.confirmed", f"payment:{payment.id}")
    return payment


def billing_balance(session: Session, billing_record_id: int) -> Decimal:
    record = session.get(BillingRecord, billing_record_id)
    if record is None:
        raise ValueError("Billing record was not found.")
    paid = session.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.billing_record_id == billing_record_id,
            Payment.status == "confirmed",
        )
    )
    return max(Decimal("0.00"), Decimal(record.amount_due) - Decimal(paid or 0))


def billing_rows(session: Session) -> list[tuple[BillingRecord, Decimal]]:
    records = list(
        session.scalars(select(BillingRecord).order_by(BillingRecord.billing_month.desc()))
    )
    return [(record, billing_balance(session, record.id)) for record in records]


def payments_for_record(session: Session, billing_record_id: int) -> list[Payment]:
    return list(
        session.scalars(
            select(Payment)
            .where(Payment.billing_record_id == billing_record_id)
            .order_by(Payment.created_at.desc())
        )
    )
