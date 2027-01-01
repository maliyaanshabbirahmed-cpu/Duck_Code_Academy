# Duck_Code Academy

**Learn. Build. Innovate.**

Duck_Code Academy is a database-backed public website and administrator dashboard for the academy's in-person technology courses. It uses Streamlit, PostgreSQL, SQLAlchemy, and Alembic.

## What is included

- Public home and published-course pages, plus a request-based registration form
- Two independent administrator accounts created through a secure first-run CLI prompt
- Argon2id password hashing, account lockout after repeated failures, and 30-minute idle session expiry
- Course drafts and explicit publish/unpublish controls
- Teacher profiles and private image uploads
- Registration review with manual contact tracking
- Monthly PKR billing, pending and confirmed payments, balances, financial summaries, and downloadable receipts
- Editable public home-page copy, an administrator audit log, and a PostgreSQL migration
- Three draft Golden Duck logo concepts

New courses stay in draft until an administrator publishes them. Registration requests are never auto-admitted, and recorded payments stay pending until an administrator confirms receipt. There is no online payment gateway or student dashboard.

## Local setup

1. Install Python 3.11 or newer and PostgreSQL 16 or newer.
2. Create a virtual environment, then install the project:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -e ".[dev]"
   ```

3. Copy `.env.example` to `.env`. Set `DATABASE_URL` to your PostgreSQL connection string. Keep `.env` private.
4. Create the `duck_code_academy` database and apply the schema:

   ```powershell
   alembic upgrade head
   ```

5. Add the initial catalog as unpublished drafts:

   ```powershell
   python -m duck_code_academy.cli seed-courses
   ```

6. Initialize the two administrator accounts. The command prompts for two distinct passwords and stores only Argon2 hashes:

   ```powershell
   python -m duck_code_academy.cli init-admins
   ```

7. Start the website:

   ```powershell
   streamlit run app.py
   ```

The public site is available at `http://localhost:8501`. Sign in from **Administrator dashboard** using the usernames `m.aliyaan.shabbir` and `m.hassaan.shabbir` and the passwords set during initialization.

## Docker setup

Copy `.env.example` to `.env`, replace `POSTGRES_PASSWORD` with a long random value, then run:

```powershell
docker compose up --build
docker compose exec app python -m duck_code_academy.cli seed-courses
docker compose exec -it app python -m duck_code_academy.cli init-admins
```

The app container runs `alembic upgrade head` before starting Streamlit. PostgreSQL and teacher image storage use named persistent volumes. The local app port binds to `127.0.0.1:8501`.

## Tests

Run the automated service and security tests with:

```powershell
pytest
```

The GitHub Actions workflow also runs the migrations and a registration/billing integration test against PostgreSQL 16.

## Brand concepts

The owner still needs to choose one of the three drafts in [`docs/brand-concepts.md`](docs/brand-concepts.md) before the final wordmark and visual assets are completed.

## Privacy and security

- Public location is limited to **Kashmir Colony, Karachi, Pakistan**. Never publish the complete residential address.
- Do not commit `.env`, administrator passwords, student data, payment details, or production database credentials.
- Administrator credentials are initialized locally or in the deployment environment; they are not seeded in code or migration files.
- Store production database and application secrets in the hosting provider's secret manager. Use HTTPS, restrict database network access, and back up the PostgreSQL and upload volumes.
- A registration form submission is only a request. Admission and payment decisions require administrator action.

See [`docs/deployment.md`](docs/deployment.md) for deployment guidance and [`docs/product-requirements.md`](docs/product-requirements.md) for the source product requirements.
