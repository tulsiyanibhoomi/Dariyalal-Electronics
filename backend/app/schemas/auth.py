from datetime import datetime
import re
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import PasswordValidationError, validate_password_strength

_PHONE_RE = re.compile(r"^\+?[0-9]{10,15}$")


class RegisterRequest(BaseModel):
    """Customer public registration payload (never accepts role overrides)."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(..., min_length=1, max_length=150)
    email: EmailStr
    phone_number: str | None = Field(default=None, max_length=20)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name cannot be blank.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str | None) -> str | None:
        if value is None:
            return None
        compact = re.sub(r"[\s\-()]", "", value.strip())
        if not compact:
            return None
        if not _PHONE_RE.match(compact):
            raise ValueError(
                "Phone number must contain 10 to 15 digits (optional leading +)."
            )
        return compact

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        try:
            validate_password_strength(value)
        except PasswordValidationError as exc:
            raise ValueError(str(exc)) from exc
        return value


class LoginRequest(BaseModel):
    """Email/password authentication payload."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class UserPublicResponse(BaseModel):
    """Safe user profile representation excluding password hashes and tokens."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    phone_number: str | None
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    last_login_at: datetime | None


class TokenResponse(BaseModel):
    """Login response carrying short-lived JWT access token and safe user info."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserPublicResponse


class RefreshResponse(BaseModel):
    """Refresh response carrying a new short-lived JWT access token."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class LogoutResponse(BaseModel):
    """Logout confirmation payload."""

    message: str
