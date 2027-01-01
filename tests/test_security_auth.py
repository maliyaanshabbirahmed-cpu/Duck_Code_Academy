from duck_code_academy.models import AdminUser
from duck_code_academy.security import hash_password, verify_password
from duck_code_academy.services.auth import authenticate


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
    assert authenticate(session, "M.ALIYAAN.SHABBIR", "Another-long-private-password-83!") is not None
    assert authenticate(session, "m.aliyaan.shabbir", "wrong-password") is None
    assert authenticate(session, "unknown", "Another-long-private-password-83!") is None
