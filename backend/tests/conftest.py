import asyncio
from collections.abc import AsyncGenerator, Iterator
import sys

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


def _resolve_isolated_test_db_url() -> str:
    """Resolve a dedicated test database URL distinct from the development DB."""
    settings = get_settings()
    if settings.test_database_url and settings.test_database_url.strip():
        return settings.test_database_url.strip()

    if not settings.is_database_configured or not settings.database_url:
        pytest.skip("DATABASE_URL is not configured.")

    dev_url = make_url(settings.database_url)
    test_db_name = f"{dev_url.database}_test"
    assert test_db_name != dev_url.database
    return dev_url.set(database=test_db_name).render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def test_db_url() -> str:
    """Provision and migrate an isolated PostgreSQL test database for the session."""
    resolved_url = _resolve_isolated_test_db_url()
    parsed = make_url(resolved_url)
    test_db_name = parsed.database
    maintenance_url = parsed.set(database="postgres")

    admin_engine = create_engine(maintenance_url, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :db_name"),
                {"db_name": test_db_name},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{test_db_name}"'))
    finally:
        admin_engine.dispose()

    schema_engine = create_engine(resolved_url)
    try:
        Base.metadata.drop_all(bind=schema_engine)
        Base.metadata.create_all(bind=schema_engine)
    finally:
        schema_engine.dispose()

    return resolved_url


@pytest.fixture()
def clean_test_db(test_db_url: str) -> Iterator[str]:
    """Reset test tables in the isolated test database before each test."""
    sync_engine = create_engine(test_db_url)
    try:
        with sync_engine.begin() as conn:
            conn.execute(
                text(
                    "TRUNCATE TABLE products, categories, brands, refresh_tokens, users CASCADE"
                )
            )
        yield test_db_url
    finally:
        sync_engine.dispose()


@pytest.fixture()
def client(clean_test_db: str) -> Iterator[TestClient]:
    """FastAPI TestClient backed exclusively by the isolated test database."""
    async_engine = create_async_engine(clean_test_db, pool_pre_ping=True)
    session_factory = async_sessionmaker(
        bind=async_engine,
        class_=AsyncSession,
        autoflush=False,
        expire_on_commit=False,
    )

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        asyncio.run(async_engine.dispose())
