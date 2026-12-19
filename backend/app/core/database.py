from collections.abc import AsyncGenerator

from fastapi import HTTPException, status
from sqlalchemy import MetaData, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Declarative base for all future SQLAlchemy 2.x ORM models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    """Return or lazily initialize the SQLAlchemy async engine."""
    global _engine
    if _engine is not None:
        return _engine

    settings = get_settings()
    if not settings.is_database_configured or not settings.database_url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Create backend/.env from "
            "backend/.env.example with valid PostgreSQL credentials."
        )

    _engine = create_async_engine(
        settings.database_url,
        echo=settings.db_echo,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
    )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return or lazily initialize the async session factory."""
    global _session_factory
    if _session_factory is not None:
        return _session_factory

    engine = get_engine()
    _session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        autoflush=False,
        expire_on_commit=False,
    )
    return _session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency providing a scoped AsyncSession per request."""
    try:
        session_factory = get_session_factory()
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    async with session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def check_database_connection() -> tuple[bool, str]:
    """Verify PostgreSQL connectivity by opening a session and running SELECT 1."""
    try:
        session_factory = get_session_factory()
    except RuntimeError as exc:
        return False, str(exc)

    try:
        async with session_factory() as session:
            result = await session.execute(text("SELECT 1"))
            value = result.scalar_one()
            if value == 1:
                return True, "connected"
            return False, f"unexpected SELECT 1 result: {value}"
    except SQLAlchemyError as exc:
        return False, f"PostgreSQL connection failed: {exc.__class__.__name__}"
    except OSError as exc:
        return False, f"Database network error: {exc.__class__.__name__}"


async def dispose_engine() -> None:
    """Dispose the SQLAlchemy engine and reset cached factories on shutdown."""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _session_factory = None
