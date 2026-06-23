"""
Pytest configuration and shared fixtures.
"""

from typing import Generator
import socket
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies.db import get_db
from app.core.config import get_settings
from app.main import app

settings = get_settings()


def is_db_reachable() -> bool:
    """Helper to check if the database host is reachable."""
    try:
        # Resolve host and attempt connection
        host = settings.POSTGRES_HOST
        port = settings.POSTGRES_PORT
        with socket.create_connection((host, port), timeout=1.0):
            return True
    except Exception:
        return False


# Setup test database engine using the application settings database URL
engine = create_engine(settings.database_url)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session")
def db_engine():
    """Session-wide database engine."""
    yield engine


@pytest.fixture(scope="function")
def db(db_engine) -> Generator[Session, None, None]:
    """
    Create a new database session for a test.
    Wraps the session in a transaction and rolls it back after the test completes.
    Skips the test if the database is unreachable.
    """
    if not is_db_reachable():
        pytest.skip("Database is unreachable")

    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def client() -> Generator[TestClient, None, None]:
    """
    FastAPI TestClient without database overrides (for static/version endpoints).
    """
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="function")
def db_client(db: Session) -> Generator[TestClient, None, None]:
    """
    FastAPI TestClient with overridden get_db dependency for database-dependent endpoints.
    """
    def _override_get_db() -> Generator[Session, None, None]:
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
