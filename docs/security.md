# Authentication and security

## Administrator sign-in

- The two administrator accounts are created through the interactive `init-admins` command. It prompts for two different passwords and stores only Argon2id hashes.
- Passwords must be at least 14 characters and cannot exceed 1024 characters. Passwords are never seeded in migrations or checked into source.
- Five consecutive failed attempts lock an active account for 15 minutes. The login form gives the same generic error for invalid usernames, invalid passwords, inactive accounts, and locked accounts. Unknown usernames perform a dummy Argon2 verification to reduce account-enumeration timing differences.
- Successful sign-in resets the failure counter and updates `last_login_at`. Login failures and account lockouts are written to the administrator audit log when the username maps to an active account.
- Administrator sessions expire after 30 minutes without interaction. Account activity is checked again on every dashboard rerun.
- The dashboard cannot create, edit, or remove administrator credentials or system-level security settings.

## Data and application controls

- Public pages query only published courses. Registration submissions create review requests and references; they do not admit students.
- Payment entries start as pending. An administrator must confirm receipt before a payment affects balances or financial summaries.
- Database input uses SQLAlchemy parameters and schema constraints. Forms validate required fields and service functions enforce state transitions.
- Teacher images have a size and dimension limit, are decoded and re-encoded to remove metadata, and are stored under generated filenames in the private uploads volume.
- `.env`, local database files, and uploaded files are excluded from version control.

## Production deployment

- Use HTTPS through a reverse proxy. Streamlit should not be exposed directly to the public internet.
- Keep PostgreSQL on a private network and store `DATABASE_URL` in the deployment secret manager.
- Back up the PostgreSQL data volume and teacher image volume. Restrict production backups to authorized operators.
- Do not put the complete residential address in public content. Confirmed students may receive any additional location details privately.
- If an administrator forgets a password, use an owner-controlled database recovery procedure. Do not add password changes to the ordinary dashboard.
