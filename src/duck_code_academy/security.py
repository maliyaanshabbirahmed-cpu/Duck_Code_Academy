"""Password hashing and validation."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)


def validate_password(password: str) -> None:
    if len(password) < 14:
        raise ValueError("Use a password with at least 14 characters.")
    if len(password) > 1024:
        raise ValueError("Password must be 1024 characters or fewer.")
    if password.strip() != password:
        raise ValueError("Password cannot start or end with whitespace.")


def hash_password(password: str) -> str:
    validate_password(password)
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    if (
        not isinstance(password_hash, str)
        or not isinstance(password, str)
        or len(password) > 1024
        or len(password_hash) > 512
    ):
        return False
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False
