from datetime import date
from decimal import Decimal
from time import time

import streamlit as st
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from duck_code_academy.models import (
    AdminUser,
    AuditLog,
    BillingRecord,
    Course,
    Payment,
    Registration,
    SiteContent,
    Teacher,
)
from duck_code_academy.services.audit import record_action
from duck_code_academy.services.auth import authenticate, get_active_admin, session_has_expired
from duck_code_academy.services.billing import (
    PAYMENT_METHODS,
    billing_balance,
    billing_rows,
    confirm_payment,
    create_billing_record,
    payments_for_record,
    record_payment,
)
from duck_code_academy.services.content import save_content, save_teacher
from duck_code_academy.services.courses import all_courses, save_course, set_course_status
from duck_code_academy.services.registrations import list_registrations, update_registration
from duck_code_academy.storage import save_teacher_image
from duck_code_academy.ui.shared import db_session, show_database_error


def render() -> None:
    st.title("Administrator dashboard")
    if "admin_id" not in st.session_state:
        _login()
        return
    if session_has_expired(st.session_state.get("admin_last_activity")):
        _clear_login_state()
        st.warning("Your administrator session expired. Sign in again to continue.")
        _login()
        return
    st.session_state.admin_last_activity = time()
    try:
        with db_session() as session:
            admin = get_active_admin(session, st.session_state.admin_id)
            if admin is None:
                _clear_login_state()
                st.warning(
                    "Your administrator account is inactive. Sign in again or contact the system owner."
                )
                return
            st.caption(f"Signed in as {admin.full_name}")
            if st.button("Sign out", key="admin-sign-out"):
                record_action(session, admin.id, "admin.signed_out", f"admin:{admin.id}")
                _clear_login_state()
                st.rerun()
            _dashboard(session, admin)
    except SQLAlchemyError as error:
        show_database_error(error)


def _login() -> None:
    st.subheader("Administrator sign in")
    with st.form("admin-login"):
        username = st.text_input("Username", autocomplete="username", max_chars=80)
        password = st.text_input(
            "Password", type="password", autocomplete="current-password", max_chars=1024
        )
        submitted = st.form_submit_button("Sign in", type="primary")
    if submitted:
        try:
            with db_session() as session:
                admin = authenticate(session, username, password)
                if admin is None:
                    st.error("Sign in failed. Check the credentials or wait before retrying.")
                else:
                    record_action(session, admin.id, "admin.signed_in", f"admin:{admin.id}")
                    st.session_state.admin_id = admin.id
                    st.session_state.admin_name = admin.full_name
                    st.session_state.admin_last_activity = time()
                    st.rerun()
        except SQLAlchemyError as error:
            show_database_error(error)


def _clear_login_state() -> None:
    for key in ("admin_id", "admin_name", "admin_last_activity"):
        st.session_state.pop(key, None)


def _dashboard(session, admin: AdminUser) -> None:
    tabs = st.tabs(
        [
            "Overview",
            "Courses",
            "Teachers",
            "Registrations",
            "Billing",
            "Website content",
            "Audit log",
        ]
    )
    with tabs[0]:
        _overview(session)
    with tabs[1]:
        _courses(session, admin)
    with tabs[2]:
        _teachers(session, admin)
    with tabs[3]:
        _registrations(session, admin)
    with tabs[4]:
        _billing(session, admin)
    with tabs[5]:
        _content(session, admin)
    with tabs[6]:
        _audit_log(session)


def _overview(session) -> None:
    st.subheader("Academy overview")
    registration_count = session.scalar(select(func.count(Registration.id))) or 0
    published_count = (
        session.scalar(select(func.count(Course.id)).where(Course.status == "published")) or 0
    )
    due_total = sum((balance for _, balance in billing_rows(session)), Decimal("0.00"))
    collected = session.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == "confirmed")
    ) or Decimal("0.00")
    first, second, third, fourth = st.columns(4)
    first.metric("Registration requests", registration_count)
    second.metric("Published courses", published_count)
    third.metric("Collected (confirmed)", f"PKR {Decimal(collected):,.2f}")
    fourth.metric("Outstanding balance", f"PKR {due_total:,.2f}")
    st.caption("Payments appear in collected totals only after an administrator confirms them.")


def _courses(session, admin: AdminUser) -> None:
    st.subheader("Course management")
    courses = all_courses(session)
    selected = st.selectbox(
        "Edit a course or choose New course",
        [None, *courses],
        format_func=lambda item: "New course" if item is None else f"{item.title} ({item.status})",
        key="course-selection",
    )
    teachers = list(
        session.scalars(select(Teacher).where(Teacher.is_active.is_(True)).order_by(Teacher.name))
    )
    current = selected
    with st.form("course-editor"):
        title = st.text_input("Title", value=current.title if current else "")
        summary = st.text_input(
            "Short summary", value=current.summary if current else "", max_chars=400
        )
        description = st.text_area("Description", value=current.description if current else "")
        left, right = st.columns(2)
        duration = left.number_input(
            "Duration (weeks)", min_value=0, value=current.duration_weeks or 0 if current else 0
        )
        fee = right.number_input(
            "Fee (PKR)", min_value=0.0, value=float(current.fee_pkr) if current else 0.0, step=500.0
        )
        schedule = st.text_input(
            "Schedule", value=current.schedule if current else "Schedule shared after inquiry"
        )
        teacher_choices = [None, *teachers]
        current_teacher = next(
            (
                item
                for item in teacher_choices
                if item and current and item.id == current.teacher_id
            ),
            None,
        )
        teacher = st.selectbox(
            "Instructor",
            teacher_choices,
            index=teacher_choices.index(current_teacher),
            format_func=lambda item: "Unassigned" if item is None else item.name,
        )
        submitted = st.form_submit_button("Save course", type="primary")
    if submitted:
        try:
            course = save_course(
                session,
                admin.id,
                current.id if current else None,
                {
                    "title": title,
                    "summary": summary,
                    "description": description,
                    "duration_weeks": int(duration),
                    "fee_pkr": fee,
                    "schedule": schedule,
                    "teacher_id": teacher.id if teacher else None,
                },
            )
            st.success(f"Saved {course.title}. New courses start as drafts.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))
    if selected is not None:
        status = st.selectbox(
            "Publication status",
            ["draft", "published", "unpublished", "archived"],
            index=["draft", "published", "unpublished", "archived"].index(selected.status),
            key="course-status",
        )
        if st.button("Apply status", key="apply-course-status"):
            try:
                set_course_status(session, admin.id, selected.id, status)
                st.success(f"Course is now {status}.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))


def _teachers(session, admin: AdminUser) -> None:
    st.subheader("Teacher management")
    teachers = list(session.scalars(select(Teacher).order_by(Teacher.name)))
    selected = st.selectbox(
        "Edit a teacher or choose New teacher",
        [None, *teachers],
        format_func=lambda item: "New teacher" if item is None else item.name,
        key="teacher-selection",
    )
    with st.form("teacher-editor"):
        name = st.text_input("Name", value=selected.name if selected else "")
        title = st.text_input("Title", value=selected.title if selected else "Instructor")
        bio = st.text_area("Biography", value=selected.bio if selected else "")
        photo = st.file_uploader(
            "Profile image (JPG, PNG, WebP; max 5 MB)", type=["jpg", "jpeg", "png", "webp"]
        )
        save = st.form_submit_button("Save teacher", type="primary")
    if save:
        try:
            photo_path = save_teacher_image(photo) if photo else None
            teacher = save_teacher(
                session, admin.id, selected.id if selected else None, name, title, bio, photo_path
            )
            st.success(f"Saved {teacher.name}.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))
    if teachers:
        st.dataframe(
            [
                {"Name": item.name, "Title": item.title, "Active": item.is_active}
                for item in teachers
            ],
            use_container_width=True,
            hide_index=True,
        )


def _registrations(session, admin: AdminUser) -> None:
    st.subheader("Registration requests")
    registrations = list_registrations(session)
    if not registrations:
        st.info("No requests yet.")
        return
    course_names = {course.id: course.title for course in session.scalars(select(Course))}
    st.dataframe(
        [
            {
                "Reference": item.reference,
                "Student": item.student_name,
                "Course": course_names.get(item.course_id, ""),
                "Status": item.status,
                "Submitted": item.created_at,
            }
            for item in registrations
        ],
        use_container_width=True,
        hide_index=True,
    )
    selected = st.selectbox(
        "Review request",
        registrations,
        format_func=lambda item: f"{item.reference} · {item.student_name}",
        key="registration-selection",
    )
    st.write(f"**Email:** {selected.email}  ·  **Phone:** {selected.phone}")
    st.write(f"**Course:** {course_names.get(selected.course_id, 'Unknown')}")
    if selected.message:
        st.write(f"**Student message:** {selected.message}")
    with st.form("registration-review"):
        status = st.selectbox(
            "Request status",
            ["new", "in_review", "contacted", "closed"],
            index=["new", "in_review", "contacted", "closed"].index(selected.status),
        )
        notes = st.text_area("Private administrator notes", value=selected.administrator_notes)
        save = st.form_submit_button("Save review")
    if save:
        update_registration(session, admin.id, selected.id, status, notes)
        st.success("Registration review saved. This does not confirm admission.")
        st.rerun()


def _billing(session, admin: AdminUser) -> None:
    st.subheader("Monthly billing and payments")
    registrations = list_registrations(session)
    if not registrations:
        st.info("Create a billing record after receiving a registration request.")
        return
    left, right = st.columns(2)
    with left:
        st.markdown("#### Create monthly bill")
        with st.form("billing-create"):
            registration = st.selectbox(
                "Student request",
                registrations,
                format_func=lambda item: f"{item.student_name} · {item.reference}",
            )
            month = st.date_input("Billing month", value=date.today().replace(day=1))
            amount_due = st.number_input("Amount due (PKR)", min_value=0.0, step=500.0)
            due_date = st.date_input("Due date", value=date.today())
            notes = st.text_input("Notes")
            create = st.form_submit_button("Create bill")
        if create:
            try:
                create_billing_record(
                    session,
                    admin.id,
                    registration.id,
                    month,
                    Decimal(str(amount_due)),
                    due_date,
                    notes,
                )
            except IntegrityError:
                session.rollback()
                st.error("A monthly bill already exists for this student and month.")
            else:
                st.success("Monthly billing record created.")
                st.rerun()
    rows = billing_rows(session)
    with right:
        st.markdown("#### Record a payment")
        if not rows:
            st.info("Create a billing record first.")
        else:
            with st.form("payment-create"):
                billing_record, balance = st.selectbox(
                    "Bill",
                    rows,
                    format_func=lambda row: (
                        f"#{row[0].id} · {row[0].billing_month:%Y-%m} · PKR {row[1]:,.2f} outstanding"
                    ),
                )
                amount = st.number_input(
                    "Amount received (PKR)",
                    min_value=0.01,
                    value=float(balance) if balance else 0.01,
                    step=500.0,
                )
                method = st.selectbox("Method", sorted(PAYMENT_METHODS))
                external_reference = st.text_input("Receipt or transfer reference")
                payment_notes = st.text_input("Payment notes")
                record = st.form_submit_button("Record as pending")
            if record:
                record_payment(
                    session,
                    admin.id,
                    billing_record.id,
                    Decimal(str(amount)),
                    method,
                    external_reference=external_reference,
                    notes=payment_notes,
                )
                st.success(
                    "Payment recorded as pending. Confirm it after verifying receipt of funds."
                )
                st.rerun()
    if rows:
        st.markdown("#### Outstanding balances")
        st.dataframe(
            [
                {
                    "Bill": record.id,
                    "Month": record.billing_month,
                    "Student request": record.registration_id,
                    "Amount due (PKR)": record.amount_due,
                    "Outstanding (PKR)": balance,
                }
                for record, balance in rows
            ],
            use_container_width=True,
            hide_index=True,
        )
        pending = list(
            session.scalars(
                select(Payment).where(Payment.status == "pending").order_by(Payment.created_at)
            )
        )
        if pending:
            payment = st.selectbox(
                "Pending payment to verify",
                pending,
                format_func=lambda item: (
                    f"Payment #{item.id} · PKR {item.amount:,.2f} · {item.method}"
                ),
            )
            if st.button("Confirm receipt of this payment", type="primary"):
                confirm_payment(session, admin.id, payment.id)
                st.success("Payment confirmed and added to collected funds.")
                st.rerun()
        billing_record = st.selectbox(
            "Download receipt",
            [item for item, _ in rows],
            format_func=lambda item: f"Bill #{item.id} · {item.billing_month:%Y-%m}",
            key="receipt-bill",
        )
        registration = session.get(Registration, billing_record.registration_id)
        receipt = _receipt_text(
            billing_record, registration, billing_balance(session, billing_record.id)
        )
        st.download_button(
            "Download billing receipt",
            receipt,
            file_name=f"duck-code-receipt-{billing_record.id}.txt",
            mime="text/plain",
        )
        payments = payments_for_record(session, billing_record.id)
        st.markdown("#### Payment history")
        st.dataframe(
            [
                {
                    "Payment": item.id,
                    "Amount (PKR)": item.amount,
                    "Method": item.method,
                    "Status": item.status,
                    "Received": item.received_at,
                }
                for item in payments
            ],
            use_container_width=True,
            hide_index=True,
        )


def _receipt_text(record: BillingRecord, registration: Registration, balance: Decimal) -> str:
    paid = Decimal(record.amount_due) - balance
    return (
        "Duck_Code Academy — Billing receipt\n"
        f"Bill: {record.id}\nStudent reference: {registration.reference}\n"
        f"Billing month: {record.billing_month:%B %Y}\n"
        f"Amount due: PKR {record.amount_due:,.2f}\n"
        f"Confirmed payments: PKR {paid:,.2f}\n"
        f"Outstanding balance: PKR {balance:,.2f}\n"
        "This receipt reflects administrator-entered records."
    )


def _content(session, admin: AdminUser) -> None:
    st.subheader("Website content")
    st.caption("The public location remains fixed at Kashmir Colony, Karachi, Pakistan.")
    values = {item.key: item.value for item in session.scalars(select(SiteContent))}
    with st.form("website-content"):
        headline = st.text_input(
            "Home headline", values.get("hero_headline", "Build skills for what comes next.")
        )
        subheadline = st.text_area("Home introduction", values.get("hero_subheadline", ""))
        about = st.text_area("About the academy", values.get("about_text", ""))
        save = st.form_submit_button("Save public content", type="primary")
    if save:
        save_content(session, admin.id, "hero_headline", headline)
        save_content(session, admin.id, "hero_subheadline", subheadline)
        save_content(session, admin.id, "about_text", about)
        st.success("Public website content saved.")
        st.rerun()


def _audit_log(session) -> None:
    st.subheader("Administrator audit log")
    rows = list(session.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(500)))
    st.dataframe(
        [
            {
                "Time": row.created_at,
                "Administrator ID": row.administrator_id,
                "Action": row.action,
                "Affected record": row.affected_record,
                "Details": row.details,
            }
            for row in rows
        ],
        use_container_width=True,
        hide_index=True,
    )
