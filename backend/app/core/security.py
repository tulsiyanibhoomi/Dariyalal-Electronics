import re

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

_PASSWORD_HASHER = PasswordHasher(type=Type.ID)
_UPPER_RE = re.compile(r"[A-Z]")
_LOWER_RE = re.compile(r"[a-z]")
_DIGIT_RE = re.compile(r"\d")
_SPECIAL_RE = re.compile(r"[^A-Za-z0-9\s]")


class PasswordValidationError(ValueError):
    """Raised when a plain-text password fails strength requirements."""


def validate_password_strength(password: str) -> None:
    """Validate basic password strength rules without exposing secret contents."""
    if not isinstance(password, str) or not password:
        raise PasswordValidationError("Password must be a non-empty string.")
    if password.strip() != password:
        raise PasswordValidationError(
            "Password cannot start or end with whitespace."
        )
    if len(password) < MIN_PASSWORD_LENGTH:
        raise PasswordValidationError(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
        )
    if len(password) > MAX_PASSWORD_LENGTH:
        raise PasswordValidationError(
            f"Password must not exceed {MAX_PASSWORD_LENGTH} characters."
        )
    if not _UPPER_RE.search(password):
        raise PasswordValidationError(
            "Password must contain at least one uppercase letter."
        )
    if not _LOWER_RE.search(password):
        raise PasswordValidationError(
            "Password must contain at least one lowercase letter."
        )
    if not _DIGIT_RE.search(password):
        raise PasswordValidationError(
            "Password must contain at least one digit."
        )
    if not _SPECIAL_RE.search(password):
        raise PasswordValidationError(
            "Password must contain at least one special character."
        )


def hash_password(password: str, *, validate: bool = True) -> str:
    """Hash a plain-text password using Argon2id."""
    if validate:
        validate_password_strength(password)
    elif not isinstance(password, str) or not password:
        raise PasswordValidationError("Password must be a non-empty string.")
    return _PASSWORD_HASHER.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against an Argon2 hash."""
    if (
        not isinstance(plain_password, str)
        or not isinstance(hashed_password, str)
        or not plain_password
        or not hashed_password
    ):
        return False

    try:
        return _PASSWORD_HASHER.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def needs_rehash(hashed_password: str) -> bool:
    """Return True if an existing Argon2 hash uses outdated parameters."""
    if not isinstance(hashed_password, str) or not hashed_password:
        return False
    try:
        return _PASSWORD_HASHER.check_needs_rehash(hashed_password)
    except InvalidHashError:
        return False
