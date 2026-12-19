import uuid

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    PasswordValidationError,
    hash_password,
    needs_rehash,
    verify_password,
)
from app.models import Base, User, UserRole


def test_user_model_registered_in_metadata() -> None:
    """User model is registered in Base.metadata with expected columns and defaults."""
    assert "users" in Base.metadata.tables
    users_table = Base.metadata.tables["users"]
    expected_cols = {
        "id",
        "full_name",
        "email",
        "phone_number",
        "hashed_password",
        "role",
        "is_active",
        "is_verified",
        "created_at",
        "updated_at",
        "last_login_at",
    }
    assert expected_cols.issubset(users_table.c.keys())
    assert users_table.c.phone_number.nullable is True
    assert users_table.c.last_login_at.nullable is True


def test_password_hashing_and_verification() -> None:
    """Argon2id hashing produces distinct salted hashes and verifies correctly."""
    plain = "Morbi@Store2026!"
    hashed_one = hash_password(plain)
    hashed_two = hash_password(plain)

    assert hashed_one != plain
    assert hashed_one.startswith("$argon2id$")
    assert hashed_one != hashed_two
    assert verify_password(plain, hashed_one) is True
    assert verify_password("WrongPass@123", hashed_one) is False
    assert verify_password("", hashed_one) is False
    assert verify_password(plain, "not-a-valid-argon2-hash") is False
    assert needs_rehash(hashed_one) is False


@pytest.mark.parametrize(
    "weak_password",
    [
        "",
        "Short1!",
        "alllowercase1!",
        "ALLUPPERCASE1!",
        "NoDigitsHere!",
        "NoSpecialChar123",
        " LeadingSpace1!",
        "TrailingSpace1! ",
    ],
)
def test_password_validation_rejects_weak_passwords(weak_password: str) -> None:
    """Password strength validation rejects empty, short, or weak passwords."""
    with pytest.raises(PasswordValidationError):
        hash_password(weak_password)


def test_user_email_normalization_roles_and_safe_repr() -> None:
    """User normalizes email/phone/role and never exposes hashed_password in repr."""
    secret_hash = hash_password("Secure@Pass123")
    user = User(
        full_name="  Rajesh Patel  ",
        email="  Rajesh.Patel@Dariyalal.IN ",
        phone_number="   ",
        hashed_password=secret_hash,
        role=UserRole.ADMIN,
    )

    assert user.full_name == "Rajesh Patel"
    assert user.email == "rajesh.patel@dariyalal.in"
    assert user.phone_number is None
    assert user.role == "ADMIN"
    assert secret_hash not in repr(user)

    with pytest.raises(ValueError):
        User(
            full_name="Invalid Email",
            email="not-an-email",
            hashed_password=secret_hash,
        )

    with pytest.raises(ValueError):
        User(
            full_name="Invalid Role",
            email="role@dariyalal.in",
            hashed_password=secret_hash,
            role="SUPER_ROOT",
        )


def test_postgresql_user_uniqueness_constraints_isolated() -> None:
    """Verify email uniqueness and nullable phone_number uniqueness inside rolled-back tx."""
    settings = get_settings()
    if not settings.is_database_configured or not settings.database_url:
        pytest.skip("DATABASE_URL is not configured.")

    engine = create_engine(settings.database_url)
    try:
        assert "users" in inspect(engine).get_table_names()

        with engine.connect() as conn:
            outer_tx = conn.begin()
            try:
                with Session(bind=conn) as session:
                    pwd_hash = hash_password("TestUser@2026!")

                    u1 = User(
                        id=uuid.uuid4(),
                        full_name="Test Customer One",
                        email=f"test_u1_{uuid.uuid4().hex[:8]}@example.com",
                        phone_number=None,
                        hashed_password=pwd_hash,
                        role=UserRole.CUSTOMER,
                    )
                    u2 = User(
                        id=uuid.uuid4(),
                        full_name="Test Customer Two",
                        email=f"test_u2_{uuid.uuid4().hex[:8]}@example.com",
                        phone_number=None,
                        hashed_password=pwd_hash,
                        role=UserRole.STAFF,
                    )
                    session.add_all([u1, u2])
                    session.flush()

                    # Duplicate normalized email must fail unique constraint
                    with session.begin_nested():
                        dup_email = User(
                            id=uuid.uuid4(),
                            full_name="Duplicate Email",
                            email=u1.email.upper(),
                            hashed_password=pwd_hash,
                        )
                        session.add(dup_email)
                        with pytest.raises(IntegrityError):
                            session.flush()

                    # Duplicate non-null phone_number must fail partial unique index
                    phone = f"+9199{uuid.uuid4().int % 10**8:08d}"
                    u3 = User(
                        id=uuid.uuid4(),
                        full_name="Phone Owner",
                        email=f"test_u3_{uuid.uuid4().hex[:8]}@example.com",
                        phone_number=phone,
                        hashed_password=pwd_hash,
                    )
                    session.add(u3)
                    session.flush()

                    with session.begin_nested():
                        dup_phone = User(
                            id=uuid.uuid4(),
                            full_name="Duplicate Phone",
                            email=f"test_u4_{uuid.uuid4().hex[:8]}@example.com",
                            phone_number=phone,
                            hashed_password=pwd_hash,
                        )
                        session.add(dup_phone)
                        with pytest.raises(IntegrityError):
                            session.flush()
            finally:
                outer_tx.rollback()
    finally:
        engine.dispose()
