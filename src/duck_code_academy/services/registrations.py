import secrets
import string

from sqlalchemy import select
from sqlalchemy.orm import Session

from duck_code_academy.models import Course, Registration
from duck_code_academy.services.audit import record_action


def _new_reference() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "DCA-" + "".join(secrets.choice(alphabet) for _ in range(10))


def submit_registration(
    session: Session,
    *,
    student_name: str,
    email: str,
    phone: str,
    course_id: int,
    message: str = "",
) -> Registration:
    course = session.get(Course, course_id)
    if course is None or course.status != "published":
        raise ValueError("This course is not accepting registration requests.")
    name, email, phone = student_name.strip(), email.strip().lower(), phone.strip()
    if not name or "@" not in email or not phone:
        raise ValueError("Enter your name, a valid email address, and a phone number.")
    registration = Registration(
        reference=_new_reference(),
        student_name=name[:160],
        email=email[:254],
        phone=phone[:40],
        course_id=course.id,
        message=message.strip()[:5000],
        status="new",
    )
    session.add(registration)
    session.flush()
    return registration


def list_registrations(session: Session) -> list[Registration]:
    return list(session.scalars(select(Registration).order_by(Registration.created_at.desc())))


def update_registration(
    session: Session,
    admin_id: int,
    registration_id: int,
    status: str,
    notes: str,
) -> Registration:
    if status not in {"new", "in_review", "contacted", "closed"}:
        raise ValueError("Unsupported registration status.")
    registration = session.get(Registration, registration_id)
    if registration is None:
        raise ValueError("Registration was not found.")
    registration.status = status
    registration.administrator_notes = notes.strip()[:5000]
    record_action(session, admin_id, "registration.updated", f"registration:{registration.id}")
    return registration
