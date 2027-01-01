from sqlalchemy import select
from sqlalchemy.orm import Session

from duck_code_academy.models import SiteContent, Teacher
from duck_code_academy.services.audit import record_action


def save_content(session: Session, admin_id: int, key: str, value: str) -> SiteContent:
    key = key.strip().lower()
    if not key or len(key) > 100:
        raise ValueError("Content key must be 1 to 100 characters.")
    item = session.scalar(select(SiteContent).where(SiteContent.key == key))
    action = "content.created" if item is None else "content.updated"
    if item is None:
        item = SiteContent(key=key, value=value.strip(), updated_by=admin_id)
        session.add(item)
    else:
        item.value = value.strip()
        item.updated_by = admin_id
    session.flush()
    record_action(session, admin_id, action, f"site_content:{key}")
    return item


def public_content(session: Session) -> dict[str, str]:
    return {item.key: item.value for item in session.scalars(select(SiteContent))}


def save_teacher(
    session: Session,
    admin_id: int,
    teacher_id: int | None,
    name: str,
    title: str,
    bio: str,
    photo_path: str | None = None,
) -> Teacher:
    name = name.strip()
    if not name:
        raise ValueError("Teacher name is required.")
    teacher = session.get(Teacher, teacher_id) if teacher_id else None
    if teacher is None:
        teacher = Teacher(name=name, title=title.strip() or "Instructor", bio=bio.strip())
        session.add(teacher)
        action = "teacher.created"
    else:
        teacher.name = name
        teacher.title = title.strip() or "Instructor"
        teacher.bio = bio.strip()
        action = "teacher.updated"
    if photo_path is not None:
        teacher.photo_path = photo_path
    session.flush()
    record_action(session, admin_id, action, f"teacher:{teacher.id}")
    return teacher
