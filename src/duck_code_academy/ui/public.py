import streamlit as st
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from duck_code_academy.models import Teacher
from duck_code_academy.services.content import public_content
from duck_code_academy.services.courses import public_courses
from duck_code_academy.services.registrations import submit_registration
from duck_code_academy.storage import is_stored_image
from duck_code_academy.ui.shared import db_session, show_database_error

PUBLIC_LOCATION = "Kashmir Colony, Karachi, Pakistan"


def home() -> None:
    st.title("Duck_Code Academy")
    st.caption("Learn. Build. Innovate.")
    try:
        with db_session() as session:
            content = public_content(session)
            st.markdown(f"## {content.get('hero_headline', 'Build skills for what comes next.')}")
            st.write(
                content.get(
                    "hero_subheadline",
                    "Practical, in-person technology courses designed to help you build with confidence.",
                )
            )
            st.markdown("### About the academy")
            st.write(
                content.get(
                    "about_text",
                    "Duck_Code Academy offers practical technology education in small, focused classes.",
                )
            )
            st.markdown(f"**Location:** {PUBLIC_LOCATION}")
            st.info(
                "Classes are held in person. Confirmed students receive any additional location details privately."
            )
            teachers = list(
                session.scalars(
                    select(Teacher).where(Teacher.is_active.is_(True)).order_by(Teacher.name)
                )
            )
            if teachers:
                st.markdown("### Meet the instructors")
                columns = st.columns(min(3, len(teachers)))
                for index, teacher in enumerate(teachers):
                    with columns[index % len(columns)]:
                        if is_stored_image(teacher.photo_path or ""):
                            st.image(teacher.photo_path, width=150)
                        st.markdown(f"**{teacher.name}**")
                        st.caption(teacher.title)
                        if teacher.bio:
                            st.write(teacher.bio)
    except SQLAlchemyError as error:
        show_database_error(error)


def courses() -> None:
    st.title("Courses")
    try:
        with db_session() as session:
            items = public_courses(session)
            teacher_names = {
                teacher.id: teacher.name
                for teacher in session.scalars(select(Teacher).where(Teacher.is_active.is_(True)))
            }
            if not items:
                st.info(
                    "Course details will be available here soon. You can still contact the academy about upcoming classes."
                )
                return
            for course in items:
                with st.container(border=True):
                    st.subheader(course.title)
                    if course.summary:
                        st.write(course.summary)
                    if course.description:
                        st.write(course.description)
                    details = []
                    if course.duration_weeks:
                        details.append(f"{course.duration_weeks} weeks")
                    if course.fee_pkr:
                        details.append(f"PKR {course.fee_pkr:,.0f}")
                    if course.schedule:
                        details.append(course.schedule)
                    if course.teacher_id in teacher_names:
                        details.append(f"Instructor: {teacher_names[course.teacher_id]}")
                    if details:
                        st.caption(" · ".join(details))
    except SQLAlchemyError as error:
        show_database_error(error)


def request_admission() -> None:
    st.title("Request course information")
    st.write(
        "Send a request and an administrator will review it and contact you. Submission is not an admission or payment confirmation."
    )
    try:
        with db_session() as session:
            options = public_courses(session)
            if not options:
                st.info("There are no published courses available for requests yet.")
                return
            with st.form("registration-request", clear_on_submit=True):
                course = st.selectbox("Course", options, format_func=lambda item: item.title)
                name = st.text_input("Full name", max_chars=160)
                email = st.text_input("Email", max_chars=254)
                phone = st.text_input("Phone number", max_chars=40)
                message = st.text_area("Message (optional)", max_chars=5000)
                consent = st.checkbox(
                    "I agree that the academy may use these details to respond to this request."
                )
                submitted = st.form_submit_button("Send request", type="primary")
            if submitted:
                if not consent:
                    st.error("Please confirm that the academy may use these details to respond.")
                    return
                registration = submit_registration(
                    session,
                    student_name=name,
                    email=email,
                    phone=phone,
                    course_id=course.id,
                    message=message,
                )
                st.success(
                    f"Request received. Your reference is **{registration.reference}**. "
                    "An administrator will review it and contact you."
                )
    except ValueError as error:
        st.error(str(error))
    except SQLAlchemyError as error:
        show_database_error(error)
