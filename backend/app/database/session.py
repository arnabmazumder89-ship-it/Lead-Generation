from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
from ..core.config import settings
from .base import Base  # noqa: F401  -- re-exported; imported from here elsewhere

__all__ = ["Base", "engine", "SessionLocal", "get_db"]


def _engine_kwargs() -> dict:
    """Engine options for the configured dialect.

    Postgres holds real server-side connections, so it gets a bounded, recycled
    pool. SQLite keeps its old single-file settings so pointing DATABASE_URL at
    a local file still works for a throwaway run.
    """
    if not settings.DATABASE_URL.startswith("postgresql"):
        # SQLite is the only other dialect this app is run against; anything
        # else gets plain defaults rather than libpq-specific connect_args.
        if settings.DATABASE_URL.startswith("sqlite"):
            return {"connect_args": {"check_same_thread": False}}
        return {}

    return {
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_timeout": settings.DB_POOL_TIMEOUT,
        "pool_recycle": settings.DB_POOL_RECYCLE,
        # Cheap round-trip before a connection leaves the pool. Without it, a
        # connection dropped server-side (restart, idle timeout, failover)
        # surfaces as an OperationalError on some unrelated request later.
        "pool_pre_ping": True,
        "connect_args": {
            "connect_timeout": 10,
            "application_name": "lead-generation-api",
            # Pin the session timezone. timestamptz values come back converted
            # to whatever the session is set to, so without this the API would
            # emit +05:30 on one host and +00:00 on another for the same row.
            "options": "-c timezone=UTC",
        },
    }


# Create database engine - swappable via DATABASE_URL only
engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DB_ECHO,
    **_engine_kwargs(),
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency for getting database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
