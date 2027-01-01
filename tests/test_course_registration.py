import pytest

from duck_code_academy.models import AdminUser, Course
from duck_code_academy.security import hash_password
from duck_code_academy.services.courses import (
    public_courses,
    save_course,
    seed_initial_courses,
    set_course_status,
)
from duck_code_academy.services.registrations import submit_registration, update_registration


def _admin(session):
    admin = AdminUser(
        username="m.aliyaan.shabbir",
        full_name="M.Aliyaan Shabbir",
        password_hash=hash_password("Course-test-password-with-38!"),
    )
    session.add(admin)
    session.flush()
    return admin


def test_new_course_is_draft_until_explicitly_published(session):
    admin = _admin(session)
    course = save_course(
        session,
        admin.id,
        None,
        {"title": "Python Programming", "fee_pkr": "12000", "schedule": "Weekend"},
    )
    assert course.status == "draft"
    assert public_courses(session) == []
    set_course_status(session, admin.id, course.id, "published")
    assert [item.title for item in public_courses(session)] == ["Python Programming"]


def test_registration_only_accepts_published_courses_and_never_admits_automatically(session):
    admin = _admin(session)
    draft = Course(title="AI", slug="ai", status="draft")
    session.add(draft)
    session.flush()
    with pytest.raises(ValueError):
        submit_registration(
            session,
            student_name="Student",
            email="student@example.com",
            phone="03000000000",
            course_id=draft.id,
        )
    draft.status = "published"
    registration = submit_registration(
        session,
        student_name="Student Example",
        email="student@example.com",
        phone="03000000000",
        course_id=draft.id,
    )
    assert registration.reference.startswith("DCA-")
    assert registration.status == "new"
    update_registration(session, admin.id, registration.id, "contacted", "Called student")
    assert registration.status == "contacted"


def test_seed_catalog_has_one_combined_data_science_course(session):
    assert seed_initial_courses(session) == 5
    assert seed_initial_courses(session) == 0
    titles = {item.title for item in session.query(Course).all()}
    assert "Data Science & Agentic AI" in titles
    assert "Agentic AI" not in titles
