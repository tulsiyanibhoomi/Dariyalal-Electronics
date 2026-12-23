from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    needs_rehash,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User, UserRole
from app.schemas.auth import LoginRequest, RegisterRequest


class AuthServiceError(Exception):
    """Base error raised by authentication service operations."""

    def __init__(self, detail: str, status_code: int) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class ConflictError(AuthServiceError):
    """Raised when registering with an existing email or phone number."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail=detail, status_code=409)


class AuthenticationError(AuthServiceError):
    """Raised when credentials or refresh tokens are invalid, expired, or revoked."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail=detail, status_code=401)


class AccountInactiveError(AuthServiceError):
    """Raised when an inactive user attempts to authenticate or refresh."""

    def __init__(self, detail: str = "User account is inactive.") -> None:
        super().__init__(detail=detail, status_code=403)


async def register_customer(db: AsyncSession, payload: RegisterRequest) -> User:
    """Register a new customer account (always assigns CUSTOMER role)."""
    existing_email = await db.scalar(
        select(User.id).where(User.email == payload.email)
    )
    if existing_email is not None:
        raise ConflictError("An account with this email already exists.")

    if payload.phone_number is not None:
        existing_phone = await db.scalar(
            select(User.id).where(User.phone_number == payload.phone_number)
        )
        if existing_phone is not None:
            raise ConflictError("An account with this phone number already exists.")

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        phone_number=payload.phone_number,
        hashed_password=hash_password(payload.password, validate=True),
        role=UserRole.CUSTOMER.value,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(
            "An account with this email or phone number already exists."
        ) from exc

    await db.refresh(user)
    return user


async def authenticate_user(
    db: AsyncSession,
    payload: LoginRequest,
    *,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, str, int, str]:
    """Authenticate a user and issue an access token + persisted refresh token."""
    user = await db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise AuthenticationError("Invalid email or password.")

    if not user.is_active:
        raise AccountInactiveError()

    now = datetime.now(timezone.utc)
    user.last_login_at = now
    if needs_rehash(user.hashed_password):
        user.hashed_password = hash_password(payload.password, validate=False)

    settings = get_settings()
    raw_refresh = generate_refresh_token()
    refresh_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        family_id=uuid.uuid4(),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        user_agent=user_agent[:255] if user_agent else None,
        ip_address=ip_address[:64] if ip_address else None,
    )
    db.add(refresh_record)
    await db.commit()
    await db.refresh(user)

    access_token, expires_in = create_access_token(user.id, user.role)
    return user, access_token, expires_in, raw_refresh


async def rotate_refresh_token(
    db: AsyncSession,
    raw_refresh_token: str,
    *,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[str, int, str]:
    """Validate and rotate a refresh token, revoking the family on reuse."""
    if not raw_refresh_token:
        raise AuthenticationError("Refresh token is missing.")

    token_hash = hash_refresh_token(raw_refresh_token)
    token_row = await db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )
    if token_row is None:
        raise AuthenticationError("Invalid refresh token.")

    now = datetime.now(timezone.utc)

    if token_row.revoked_at is not None:
        # Reuse detection: revoke every active token in this session family.
        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == token_row.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        await db.commit()
        raise AuthenticationError("Refresh token has been revoked.")

    if token_row.expires_at <= now:
        token_row.revoked_at = now
        await db.commit()
        raise AuthenticationError("Refresh token has expired.")

    user = await db.scalar(select(User).where(User.id == token_row.user_id))
    if user is None:
        token_row.revoked_at = now
        await db.commit()
        raise AuthenticationError("Associated user account no longer exists.")

    if not user.is_active:
        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == token_row.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        await db.commit()
        raise AccountInactiveError()

    settings = get_settings()
    new_raw_refresh = generate_refresh_token()
    new_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(new_raw_refresh),
        family_id=token_row.family_id,
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        user_agent=user_agent[:255] if user_agent else None,
        ip_address=ip_address[:64] if ip_address else None,
    )
    db.add(new_token)
    await db.flush()

    token_row.revoked_at = now
    token_row.replaced_by_token_id = new_token.id
    await db.commit()

    access_token, expires_in = create_access_token(user.id, user.role)
    return access_token, expires_in, new_raw_refresh


async def revoke_refresh_token(
    db: AsyncSession, raw_refresh_token: str | None
) -> None:
    """Revoke the provided refresh token if present and not already revoked."""
    if not raw_refresh_token:
        return

    token_hash = hash_refresh_token(raw_refresh_token)
    token_row = await db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )
    if token_row is not None and token_row.revoked_at is None:
        token_row.revoked_at = datetime.now(timezone.utc)
        await db.commit()
