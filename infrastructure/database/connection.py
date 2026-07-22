"""
Async SQLAlchemy engine and session factory.

One engine per application lifetime.
Sessions are created per-request and injected via FastAPI dependency.
The domain layer never sees SQLAlchemy directly — only repositories do.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from infrastructure.settings import Settings


class Base(DeclarativeBase):
    """
    SQLAlchemy declarative base for all persistence table definitions.
    Domain entities are NOT subclasses of this — they are plain dataclasses.
    Only the persistence mapping tables inherit from Base.
    """
    pass


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def initialise_database(settings: Settings) -> None:
    """
    Called once at application startup.
    Creates the engine and session factory from settings.
    """
    global _engine, _session_factory

    _engine = create_async_engine(
        settings.database_url,
        echo=settings.database_echo,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_pre_ping=True,   # validate connections before use
    )

    _session_factory = async_sessionmaker(
        _engine,
        expire_on_commit=False,  # entities are frozen dataclasses — expiry is irrelevant
        class_=AsyncSession,
    )


def get_engine() -> AsyncEngine:
    if _engine is None:
        raise RuntimeError("Database not initialised. Call initialise_database() at startup.")
    return _engine


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database sessions.
    Each request gets its own session, committed or rolled back on exit.
    """
    if _session_factory is None:
        raise RuntimeError("Database not initialised. Call initialise_database() at startup.")

    async with _session_factory() as session:
        async with session.begin():
            yield session


async def close_database() -> None:
    """Called at application shutdown."""
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
