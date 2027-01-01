import re
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from duck_code_academy.models import Course
from duck_code_academy.services.audit import record_action

INITIAL_COURSES = (
    "Python Programming",
    "Artificial Intelligence",
    "Data Science & Agentic AI",
    "Machine Learning",
    "Web Development",
)


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if not slug:
        raise ValueError("Course title must contain letters or numbers.")
    return slug[:190]


def public_courses(session: Session) -> list[Course]:
    return list(
        session.scalars(select(Course).where(Course.status == "published").order_by(Course.title))
    )


def all_courses(session: Session) -> list[Course]:
    return list(session.scalars(select(Course).order_by(Course.title)))


def save_course(session: Session, admin_id: int, course_id: int | None, values: dict) -> Course:
    title = values["title"].strip()
    if not title:
        raise ValueError("Course title is required.")
    fee = Decimal(str(values.get("fee_pkr", "0")))
    if fee < 0:
        raise ValueError("Course fee cannot be negative.")
    course = session.get(Course, course_id) if course_id else None
    if course is None:
        course = Course(title=title, slug=slugify(title), status="draft")
        session.add(course)
        session.flush()
        action = "course.created"
    else:
        course.title = title
        course.slug = slugify(title)
        action = "course.updated"
    course.summary = values.get("summary", "").strip()
    course.description = values.get("description", "").strip()
    course.duration_weeks = values.get("duration_weeks") or None
    course.fee_pkr = fee
    course.schedule = values.get("schedule", "").strip()
    course.teacher_id = values.get("teacher_id") or None
    record_action(session, admin_id, action, f"course:{course.id}")
    return course


def set_course_status(session: Session, admin_id: int, course_id: int, status: str) -> Course:
    if status not in {"draft", "published", "unpublished", "archived"}:
        raise ValueError("Unsupported course status.")
    course = session.get(Course, course_id)
    if course is None:
        raise ValueError("Course was not found.")
    course.status = status
    record_action(session, admin_id, f"course.{status}", f"course:{course.id}")
    return course


def seed_initial_courses(session: Session) -> int:
    existing = set(session.scalars(select(Course.title)))
    added = 0
    for title in INITIAL_COURSES:
        if title not in existing:
            session.add(Course(title=title, slug=slugify(title), status="draft"))
            added += 1
    return added
