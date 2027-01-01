import secrets
from datetime import UTC, datetime, timedelta
from time import time

from argon2 import PasswordHasher
from sqlalchemy import select
from sqlalchemy.orm import Session

from duck_code_academy.models import AdminUser
from duck_code_academy.security import verify_password
from duck_code_academy.services.audit import record_action

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_DURATION = timedelta(minutes=15)
SESSION_IDLE_TIMEOUT_SECONDS = 30 * 60
_DUMMY_HASH = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2).hash(
    secrets.token_urlsafe(32)
)


def authenticate(session: Session, username: str, password: str) -> AdminUser | None:
    normalized = username.strip().lower() if isinstance(username, str) else ""
    if not normalized or len(normalized) > 80:
        verify_password(_DUMMY_HASH, password)
        return None
    user = session.scalar(
        select(AdminUser).where(AdminUser.username == normalized).with_for_update()
    )
    if user is None or not user.is_active:
        verify_password(_DUMMY_HASH, password)
        return None

    now = datetime.now(UTC)
    locked_until = user.locked_until
    if locked_until is not None and locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=UTC)
    if locked_until is not None and locked_until > now:
        verify_password(_DUMMY_HASH, password)
        return None
    if locked_until is not None:
        user.failed_login_attempts = 0
        user.locked_until = None

    if not verify_password(user.password_hash, password):
        user.failed_login_attempts += 1
        action = "auth.login_failed"
        if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
            user.locked_until = now + LOCKOUT_DURATION
            action = "auth.account_locked"
        record_action(session, user.id, action, f"admin:{user.id}")
        return None

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    return user


def get_active_admin(session: Session, admin_id: int) -> AdminUser | None:
    user = session.get(AdminUser, admin_id)
    return user if user and user.is_active else None


def session_has_expired(last_activity: float | None, now: float | None = None) -> bool:
    if not isinstance(last_activity, (float, int)):
        return True
    current_time = time() if now is None else now
    return current_time - float(last_activity) >= SESSION_IDLE_TIMEOUT_SECONDS
