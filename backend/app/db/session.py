"""
Database engine and session management.

Uses synchronous SQLAlchemy for operations.
"""

from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    echo=(settings.ENVIRONMENT == "development"),  # SQL logging in dev only
    pool_pre_ping=True,  # Detect stale connections before use
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency-injection generator for database sessions.

    The context-manager pattern guarantees the session is closed even
    if the request handler raises an exception.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
