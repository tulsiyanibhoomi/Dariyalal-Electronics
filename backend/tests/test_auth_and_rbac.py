from datetime import datetime, timedelta, timezone
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User, UserRole

STRONG_PASSWORD = "Morbi@User2026!"


def _create_user_in_db(
    db_url: str,
    *,
    email: str,
    full_name: str = "Test Account",
    role: UserRole = UserRole.CUSTOMER,
    is_active: bool = True,
    phone_number: str | None = None,
) -> User:
    """Helper to seed controlled user accounts directly into the isolated test DB."""
    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            user = User(
                full_name=full_name,
                email=email,
                phone_number=phone_number,
                hashed_password=hash_password(STRONG_PASSWORD),
                role=role.value,
                is_active=is_active,
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            return user
    finally:
        engine.dispose()


def test_health_endpoint_preserved(client: TestClient) -> None:
    """Existing /api/v1/health endpoint continues responding 200 OK."""
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_register_customer_success_and_password_hashed(
    client: TestClient, clean_test_db: str
) -> None:
    """Public registration creates a CUSTOMER account with normalized email and Argon2 hash."""
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "  Karan Mehta  ",
            "email": "  Karan.Mehta@Dariyalal.IN ",
            "phone_number": "+91 98765-43210",
            "password": STRONG_PASSWORD,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["full_name"] == "Karan Mehta"
    assert data["email"] == "karan.mehta@dariyalal.in"
    assert data["phone_number"] == "+919876543210"
    assert data["role"] == "CUSTOMER"
    assert data["is_active"] is True
    assert "hashed_password" not in data
    assert "password" not in data

    engine = create_engine(clean_test_db)
    try:
        with Session(engine) as session:
            db_user = session.scalar(
                select(User).where(User.email == "karan.mehta@dariyalal.in")
            )
            assert db_user is not None
            assert db_user.hashed_password != STRONG_PASSWORD
            assert db_user.hashed_password.startswith("$argon2id$")
            assert verify_password(STRONG_PASSWORD, db_user.hashed_password)
    finally:
        engine.dispose()


def test_register_duplicate_email_and_phone_rejected(client: TestClient) -> None:
    """Duplicate normalized emails and phone numbers are rejected with 409 Conflict."""
    first = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "User One",
            "email": "dup@dariyalal.in",
            "phone_number": "9876500001",
            "password": STRONG_PASSWORD,
        },
    )
    assert first.status_code == 201

    dup_email = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "User Two",
            "email": "DUP@DARIYALAL.IN",
            "phone_number": "9876500002",
            "password": STRONG_PASSWORD,
        },
    )
    assert dup_email.status_code == 409

    dup_phone = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "User Three",
            "email": "other@dariyalal.in",
            "phone_number": "9876500001",
            "password": STRONG_PASSWORD,
        },
    )
    assert dup_phone.status_code == 409


def test_register_prevents_public_admin_and_staff_roles(
    client: TestClient, clean_test_db: str
) -> None:
    """Public registration rejects ADMIN or STAFF role injection attempts."""
    for attempted_role in ("ADMIN", "STAFF"):
        resp = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Escalation Attempt",
                "email": f"{attempted_role.lower()}@dariyalal.in",
                "password": STRONG_PASSWORD,
                "role": attempted_role,
            },
        )
        assert resp.status_code == 422

    engine = create_engine(clean_test_db)
    try:
        with Session(engine) as session:
            assert session.scalar(select(User)) is None
    finally:
        engine.dispose()


def test_login_sets_refresh_cookie_updates_last_login_and_me(
    client: TestClient, clean_test_db: str
) -> None:
    """Login returns JWT access token, sets HttpOnly cookie, and /me loads DB user."""
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Aarti Shah",
            "email": "aarti@dariyalal.in",
            "password": STRONG_PASSWORD,
        },
    )

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "AARTI@dariyalal.in", "password": STRONG_PASSWORD},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert body["user"]["email"] == "aarti@dariyalal.in"
    assert body["user"]["last_login_at"] is not None
    assert "refresh_token" not in body

    set_cookie_header = login_resp.headers.get("set-cookie", "")
    assert "de_refresh_token=" in set_cookie_header
    assert "HttpOnly" in set_cookie_header

    raw_cookie = client.cookies.get("de_refresh_token")
    assert raw_cookie is not None

    # Confirm raw refresh token is NOT stored in DB; only SHA-256 hash is persisted
    engine = create_engine(clean_test_db)
    try:
        with Session(engine) as session:
            token_row = session.scalar(select(RefreshToken))
            assert token_row is not None
            assert token_row.token_hash != raw_cookie
            assert token_row.token_hash == hash_refresh_token(raw_cookie)
    finally:
        engine.dispose()

    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "aarti@dariyalal.in"
    assert "hashed_password" not in me_resp.json()


def test_login_invalid_credentials_and_inactive_account(
    client: TestClient, clean_test_db: str
) -> None:
    """Invalid credentials return 401 and inactive accounts are rejected with 403."""
    _create_user_in_db(
        clean_test_db,
        email="inactive@dariyalal.in",
        is_active=False,
    )
    _create_user_in_db(
        clean_test_db,
        email="active@dariyalal.in",
        is_active=True,
    )

    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "active@dariyalal.in", "password": "WrongPassword1!"},
    )
    assert bad_pw.status_code == 401

    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@dariyalal.in", "password": STRONG_PASSWORD},
    )
    assert unknown.status_code == 401

    inactive_login = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@dariyalal.in", "password": STRONG_PASSWORD},
    )
    assert inactive_login.status_code == 403


def test_access_token_validation_expiry_and_me_unauthenticated(
    client: TestClient, clean_test_db: str
) -> None:
    """/me rejects missing, tampered, and expired JWT access tokens."""
    user = _create_user_in_db(clean_test_db, email="jwtcheck@dariyalal.in")

    no_auth = client.get("/api/v1/auth/me")
    assert no_auth.status_code == 401

    invalid_token = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not.a.valid.jwt"},
    )
    assert invalid_token.status_code == 401

    expired_token, _ = create_access_token(
        user.id,
        user.role,
        expires_delta=timedelta(seconds=-10),
    )
    expired_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired_resp.status_code == 401

    valid_token, _ = create_access_token(user.id, user.role)
    valid_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {valid_token}"},
    )
    assert valid_resp.status_code == 200
    assert valid_resp.json()["id"] == str(user.id)


def test_refresh_rotation_and_reuse_detection(
    client: TestClient, clean_test_db: str
) -> None:
    """Refresh rotates cookie/DB token and revokes token family if an old token is replayed."""
    _create_user_in_db(clean_test_db, email="rotate@dariyalal.in")
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "rotate@dariyalal.in", "password": STRONG_PASSWORD},
    )
    assert login_resp.status_code == 200
    old_refresh = client.cookies.get("de_refresh_token")
    assert old_refresh is not None

    refresh_resp = client.post("/api/v1/auth/refresh")
    assert refresh_resp.status_code == 200
    new_access = refresh_resp.json()["access_token"]
    assert new_access
    new_refresh = client.cookies.get("de_refresh_token")
    assert new_refresh is not None
    assert new_refresh != old_refresh

    # New access token works
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {new_access}"},
        ).status_code
        == 200
    )

    # Replaying old_refresh triggers reuse detection and revokes the active family
    client.cookies.clear()
    client.cookies.set("de_refresh_token", old_refresh)
    replay_resp = client.post("/api/v1/auth/refresh")
    assert replay_resp.status_code == 401

    # Even the rotated new_refresh is now revoked because its family was compromised
    client.cookies.clear()
    client.cookies.set("de_refresh_token", new_refresh)
    compromised_resp = client.post("/api/v1/auth/refresh")
    assert compromised_resp.status_code == 401

    engine = create_engine(clean_test_db)
    try:
        with Session(engine) as session:
            rows = session.scalars(select(RefreshToken)).all()
            assert len(rows) == 2
            assert all(row.revoked_at is not None for row in rows)
    finally:
        engine.dispose()


def test_expired_and_invalid_refresh_tokens_and_csrf_guard(
    client: TestClient, clean_test_db: str
) -> None:
    """Reject missing, invalid, expired refresh tokens and cross-origin CSRF requests."""
    assert client.post("/api/v1/auth/refresh").status_code == 401

    client.cookies.set("de_refresh_token", "completely-invalid-token")
    assert client.post("/api/v1/auth/refresh").status_code == 401

    # Cross-site Origin must be rejected
    csrf_resp = client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": "https://evil.example.com"},
    )
    assert csrf_resp.status_code == 403

    # Seed an expired refresh token directly in the isolated test DB
    user = _create_user_in_db(clean_test_db, email="expiredref@dariyalal.in")
    raw_expired = "expired_raw_refresh_token_sample_value_123456"
    now = datetime.now(timezone.utc)
    engine = create_engine(clean_test_db)
    try:
        with Session(engine) as session:
            session.add(
                RefreshToken(
                    user_id=user.id,
                    token_hash=hash_refresh_token(raw_expired),
                    family_id=uuid.uuid4(),
                    created_at=now - timedelta(days=2),
                    expires_at=now - timedelta(hours=1),
                )
            )
            session.commit()
    finally:
        engine.dispose()

    client.cookies.clear()
    client.cookies.set("de_refresh_token", raw_expired)
    expired_resp = client.post("/api/v1/auth/refresh")
    assert expired_resp.status_code == 401


def test_logout_revokes_token_and_blocks_reuse(client: TestClient, clean_test_db: str) -> None:
    """Logout revokes refresh token in DB, clears cookie, and rejects subsequent refresh."""
    _create_user_in_db(clean_test_db, email="logout@dariyalal.in")
    client.post(
        "/api/v1/auth/login",
        json={"email": "logout@dariyalal.in", "password": STRONG_PASSWORD},
    )
    issued_refresh = client.cookies.get("de_refresh_token")
    assert issued_refresh is not None

    logout_resp = client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == 200
    assert "Max-Age=0" in logout_resp.headers.get("set-cookie", "")

    # Attempt to reuse the revoked token
    client.cookies.set("de_refresh_token", issued_refresh)
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_rbac_authorization_and_privilege_escalation_prevention(
    client: TestClient, clean_test_db: str
) -> None:
    """Verify Customer/Staff/Admin access rules and DB-backed role enforcement."""
    customer = _create_user_in_db(
        clean_test_db, email="cust@dariyalal.in", role=UserRole.CUSTOMER
    )
    staff = _create_user_in_db(
        clean_test_db, email="staff@dariyalal.in", role=UserRole.STAFF
    )
    admin = _create_user_in_db(
        clean_test_db, email="admin@dariyalal.in", role=UserRole.ADMIN
    )
    inactive_admin = _create_user_in_db(
        clean_test_db,
        email="deadadmin@dariyalal.in",
        role=UserRole.ADMIN,
        is_active=False,
    )

    # Unauthenticated rejected everywhere
    for path in (
        "/api/v1/access-check/customer",
        "/api/v1/access-check/staff",
        "/api/v1/access-check/admin",
    ):
        assert client.get(path).status_code == 401

    # Customer access matrix
    cust_token, _ = create_access_token(customer.id, customer.role)
    cust_hdr = {"Authorization": f"Bearer {cust_token}"}
    assert client.get("/api/v1/access-check/customer", headers=cust_hdr).status_code == 200
    assert client.get("/api/v1/access-check/staff", headers=cust_hdr).status_code == 403
    assert client.get("/api/v1/access-check/admin", headers=cust_hdr).status_code == 403

    # Forged role claim inside JWT must NOT escalate a CUSTOMER to ADMIN
    forged_token, _ = create_access_token(customer.id, UserRole.ADMIN.value)
    assert (
        client.get(
            "/api/v1/access-check/admin",
            headers={"Authorization": f"Bearer {forged_token}"},
        ).status_code
        == 403
    )

    # Staff access matrix
    staff_token, _ = create_access_token(staff.id, staff.role)
    staff_hdr = {"Authorization": f"Bearer {staff_token}"}
    assert client.get("/api/v1/access-check/customer", headers=staff_hdr).status_code == 200
    assert client.get("/api/v1/access-check/staff", headers=staff_hdr).status_code == 200
    assert client.get("/api/v1/access-check/admin", headers=staff_hdr).status_code == 403

    # Admin access matrix
    admin_token, _ = create_access_token(admin.id, admin.role)
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}
    assert client.get("/api/v1/access-check/customer", headers=admin_hdr).status_code == 200
    assert client.get("/api/v1/access-check/staff", headers=admin_hdr).status_code == 200
    assert client.get("/api/v1/access-check/admin", headers=admin_hdr).status_code == 200

    # Inactive user rejected even with valid signature & ADMIN role
    inactive_token, _ = create_access_token(inactive_admin.id, inactive_admin.role)
    assert (
        client.get(
            "/api/v1/access-check/admin",
            headers={"Authorization": f"Bearer {inactive_token}"},
        ).status_code
        == 403
    )
