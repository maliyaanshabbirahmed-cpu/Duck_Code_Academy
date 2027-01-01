# Database design

PostgreSQL is the application database. SQLAlchemy models live in `src/duck_code_academy/models.py`; Alembic migrations live in `alembic/versions`.

```mermaid
erDiagram
    ADMIN_USERS ||--o{ AUDIT_LOGS : performs
    ADMIN_USERS ||--o{ BILLING_RECORDS : creates
    ADMIN_USERS ||--o{ PAYMENTS : records
    ADMIN_USERS ||--o{ SITE_CONTENT : updates
    TEACHERS ||--o{ COURSES : teaches
    COURSES ||--o{ REGISTRATIONS : requested_for
    REGISTRATIONS ||--o{ BILLING_RECORDS : billed_by_month
    BILLING_RECORDS ||--o{ PAYMENTS : receives
```

## Important rules

- `courses.status` is checked against `draft`, `published`, `unpublished`, and `archived`. New courses are drafts. Public course queries filter to `published`.
- `registrations.status` tracks request review only. A registration request never confirms admission.
- `(registration_id, billing_month)` is unique so one student cannot accidentally receive duplicate bills for the same month.
- Payments are restricted to the supported PKR methods and start as `pending`. Only explicit administrator confirmation counts toward the balance.
- Foreign keys restrict deletion of records that have billing or payment history.
- `audit_logs` records administrator actions with an administrator ID, action name, affected record, and timestamp.

## Migrations

Apply migrations with `alembic upgrade head`. The app container runs this command before Streamlit starts. Migrations are forward-only in the deployment process; back up the database before applying a migration to an existing production database.

The GitHub Actions workflow starts a disposable PostgreSQL 16 service, applies the real Alembic migrations, and runs the PostgreSQL integration test alongside the SQLite-backed unit tests.
