from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.database import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.refresh_token import RefreshToken


class UserRole(StrEnum):
    """Initial user roles; extensible for future RBAC permissions."""

    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"
    STAFF = "STAFF"


class User(TimestampMixin, Base):
    """Core user account model for customers, staff, and administrators."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(full_name)) > 0",
            name="full_name_not_empty",
        ),
        CheckConstraint(
            "email = lower(btrim(email)) AND char_length(email) > 3",
            name="email_normalized",
        ),
        CheckConstraint(
            "char_length(btrim(role)) > 0",
            name="role_not_empty",
        ),
        Index(
            "uq_users_phone_number_not_null",
            "phone_number",
            unique=True,
            postgresql_where=text("phone_number IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(
        String(320),
        nullable=False,
        unique=True,
        index=True,
    )
    phone_number: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=UserRole.CUSTOMER.value,
        server_default=text("'CUSTOMER'"),
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
        index=True,
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        "RefreshToken",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    @validates("full_name")
    def validate_full_name(self, _key: str, value: str) -> str:
        """Trim and validate that full_name is non-empty."""
        normalized = value.strip()
        if not normalized:
            raise ValueError("full_name cannot be empty.")
        return normalized

    @validates("email")
    def normalize_email(self, _key: str, value: str) -> str:
        """Normalize email address by stripping whitespace and lowercasing."""
        normalized = value.strip().lower()
        if not normalized or "@" not in normalized:
            raise ValueError("A valid email address is required.")
        return normalized

    @validates("phone_number")
    def normalize_phone_number(self, _key: str, value: str | None) -> str | None:
        """Normalize blank phone numbers to None so optional uniqueness holds."""
        if value is None:
            return None
        normalized = value.strip()
        return normalized if normalized else None

    @validates("role")
    def validate_role(self, _key: str, value: UserRole | str) -> str:
        """Validate and normalize user role against known UserRole values."""
        raw = value.value if isinstance(value, UserRole) else str(value).strip().upper()
        return UserRole(raw).value

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role!r}>"
