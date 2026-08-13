"""SQLAlchemy engine/session setup.

Synchronous SQLAlchemy 2.0 style rather than the async engine -- for a
project of this size the added complexity of async DB drivers/session
management isn't worth it, and FastAPI's threadpool handles sync DB calls
fine at this scale. Documented here so it reads as a deliberate choice,
not an oversight.

Table creation uses `Base.metadata.create_all()` at startup rather than
Alembic migrations, to keep the setup path to one command
(`make backend-run`). Alembic is the natural next step before any real
schema change ships to a live database -- see README "Roadmap".
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_size=settings.db_pool_size,
    echo=settings.db_echo,
    pool_pre_ping=True,  # avoids stale-connection errors after DB idle/restart
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: yields a session, guarantees close() even on error."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables if they don't exist. Called once at app startup."""
    from app.models import models  # noqa: F401  (ensures models are registered on Base)

    Base.metadata.create_all(bind=engine)
