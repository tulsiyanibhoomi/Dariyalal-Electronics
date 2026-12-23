from datetime import datetime, timedelta, timezone
import hashlib
import re
import secrets
from typing import Any
import uuid

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
import jwt

from app.core.config import get_settings

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

_PASSWORD_HASHER = PasswordHasher(type=Type.ID)
_UPPER_RE = re.compile(r"[A-Z]")
_LOWER_RE = re.compile(r"[a-z]")
_DIGIT_RE = re.compile(r"\d")
_SPECIAL_RE = re.compile(r"[^A-Za-z0-9\s]")


class PasswordValidationError(ValueError):
    """Raised when a plain-text password fails strength requirements."""


class TokenError(Exception):
    """Raised when a JWT access token is missing, invalid, or expired."""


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


def _get_jwt_secret() -> str:
    """Return validated JWT signing secret from environment configuration."""
    settings = get_settings()
    if not settings.is_jwt_configured or not settings.jwt_secret_key:
        raise RuntimeError(
            "JWT_SECRET_KEY is not configured or is too weak (min 32 chars). "
            "Set a strong secret in backend/.env."
        )
    return settings.jwt_secret_key


def create_access_token(
    user_id: uuid.UUID,
    role: str,
    *,
    expires_delta: timedelta | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    settings = get_settings()
    secret = _get_jwt_secret()

    now = datetime.now(timezone.utc)
    delta = (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.access_token_expire_minutes)
    )
    exp = now + delta

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    encoded = jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)
    return encoded, max(1, int(delta.total_seconds()))


def decode_access_token(token: str) -> dict[str, Any]:
    """Verify and decode a JWT access token."""
    if not isinstance(token, str) or not token.strip():
        raise TokenError("Missing access token.")

    settings = get_settings()
    secret = _get_jwt_secret()

    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "iat", "type", "jti"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError("Invalid or expired access token.") from exc

    if payload.get("type") != "access":
        raise TokenError("Invalid token type.")

    try:
        uuid.UUID(str(payload["sub"]))
    except (ValueError, TypeError) as exc:
        raise TokenError("Invalid subject claim in access token.") from exc

    return payload


def generate_refresh_token() -> str:
    """Generate a cryptographically random opaque refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest of a raw refresh token for database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
