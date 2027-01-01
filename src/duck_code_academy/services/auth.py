from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from duck_code_academy.models import AdminUser
from duck_code_academy.security import verify_password


def authenticate(session: Session, username: str, password: str) -> AdminUser | None:
    user = session.scalar(select(AdminUser).where(AdminUser.username == username.strip().lower()))
    if user is None or not user.is_active or not verify_password(user.password_hash, password):
        return None
    user.last_login_at = datetime.now(UTC)
    return user


def get_active_admin(session: Session, admin_id: int) -> AdminUser | None:
    user = session.get(AdminUser, admin_id)
    return user if user and user.is_active else None
