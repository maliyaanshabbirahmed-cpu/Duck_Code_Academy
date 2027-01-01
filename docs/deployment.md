# Deployment guide

## Docker deployment

1. Use a Linux host with Docker Engine and the Docker Compose plugin.
2. Create a private deployment directory and place the source there.
3. Create `.env` from `.env.example`. Set `POSTGRES_PASSWORD` to a unique random value. Set `APP_ENV=production`.
4. Start the stack with `docker compose up --build -d`.
5. Seed the five draft courses with `docker compose exec app python -m duck_code_academy.cli seed-courses`.
6. Initialize the two administrator accounts interactively with `docker compose exec -it app python -m duck_code_academy.cli init-admins`.
7. Publish courses from the authenticated dashboard when their details are ready.

## Production controls

- Put an HTTPS reverse proxy in front of Streamlit and expose only the proxy publicly. The Compose file binds Streamlit to localhost.
- Keep PostgreSQL on a private network. Use a unique database password and restrict inbound connections.
- Persist and back up both the `academy-postgres` database volume and the `academy-uploads` image volume.
- Keep deployment variables in the hosting provider's secret manager. Do not commit the production `.env` file.
- Before launch, confirm the public copy contains only the approved location text and does not reveal the full residential address.
- Run the automated tests in the deployment pipeline before rollout.

## Database migrations

The app container applies Alembic migrations before Streamlit starts. For a separate deployment job, run `alembic upgrade head` once against the configured production `DATABASE_URL` before starting the web service.

## Streamlit Community Cloud

Streamlit Cloud does not run PostgreSQL on your laptop. Provision a reachable managed PostgreSQL database first, then deploy this repository (`maliyaanshabbirahmed-cpu/Duck_Code_Academy`, branch `main`, entry point `app.py`). In the app's **Settings → Secrets**, add the database connection string and environment:

```toml
DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require"
APP_ENV = "production"
```

Replace every placeholder with the values from your database provider. Keep this URL only in Streamlit's Secrets and in a trusted local environment; never commit it or paste it into public chat. The app reads `DATABASE_URL` from either the process environment or Streamlit Secrets.

Before the first visit, run `alembic upgrade head`, `python -m duck_code_academy.cli seed-courses`, and `python -m duck_code_academy.cli init-admins` from a trusted machine configured with that same database URL. The first-time administrator command prompts for both separate passwords. Streamlit Cloud's local filesystem is ephemeral, so teacher image uploads need persistent storage before relying on uploads in production.

## Initial administrator setup

`python -m duck_code_academy.cli init-admins` securely prompts for two different passwords and creates both accounts in one transaction. Run it in an interactive terminal. If both accounts already exist, a repeated run leaves them unchanged. If only one exists, the command stops so the system owner can resolve the partial setup. To rotate credentials, use a separately managed operational procedure; ordinary dashboard permissions cannot change administrator credentials.
