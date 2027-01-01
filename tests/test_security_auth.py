from datetime import UTC, datetime, timedelta

from duck_code_academy.models import AdminUser
from duck_code_academy.security import hash_password, verify_password
from duck_code_academy.services.auth import (
    LOCKOUT_DURATION,
    MAX_FAILED_ATTEMPTS,
    SESSION_IDLE_TIMEOUT_SECONDS,
    authenticate,
    session_has_expired,
)


def test_password_is_hashed_and_verified(session):
    password = "A-long-private-password-29!"
    password_hash = hash_password(password)
    assert password_hash != password
    assert password_hash.startswith("$argon2id$")
    assert verify_password(password_hash, password)
    assert not verify_password(password_hash, "incorrect password")


def test_password_minimum_length_is_enforced():
    try:
        hash_password("short")
    except ValueError as error:
        assert "14 characters" in str(error)
    else:
        raise AssertionError("short password was accepted")


def test_authentication_uses_individual_active_account(session):
    session.add(
        AdminUser(
            username="m.aliyaan.shabbir",
            full_name="M.Aliyaan Shabbir",
            password_hash=hash_password("Another-long-private-password-83!"),
        )
    )
    session.flush()
    assert (
        authenticate(session, "M.ALIYAAN.SHABBIR", "Another-long-private-password-83!") is not None
    )
    assert authenticate(session, "m.aliyaan.shabbir", "wrong-password") is None
    assert authenticate(session, "unknown", "Another-long-private-password-83!") is None


def test_repeated_failed_logins_lock_account_and_success_clears_counter(session):
    password = "Lockout-test-password-73!"
    user = AdminUser(
        username="m.hassaan.shabbir",
        full_name="M.Hassaan Shabbir",
        password_hash=hash_password(password),
    )
    session.add(user)
    session.flush()

    for _ in range(MAX_FAILED_ATTEMPTS):
        assert authenticate(session, user.username, "incorrect-password") is None
    assert user.failed_login_attempts == MAX_FAILED_ATTEMPTS
    assert user.locked_until is not None
    assert user.locked_until.replace(tzinfo=UTC) > datetime.now(UTC)
    assert authenticate(session, user.username, password) is None

    user.locked_until = datetime.now(UTC) - LOCKOUT_DURATION - timedelta(seconds=1)
    session.flush()
    assert authenticate(session, user.username, password) is user
    assert user.failed_login_attempts == 0
    assert user.locked_until is None
    assert user.last_login_at is not None


def test_admin_session_idle_timeout():
    now = 1_800_000_000.0
    assert session_has_expired(None, now)
    assert session_has_expired(now - SESSION_IDLE_TIMEOUT_SECONDS, now)
    assert session_has_expired(now - SESSION_IDLE_TIMEOUT_SECONDS - 0.1, now)
    assert not session_has_expired(now - SESSION_IDLE_TIMEOUT_SECONDS + 0.1, now)
