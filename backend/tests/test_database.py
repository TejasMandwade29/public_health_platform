"""
Integration tests for database connectivity.
"""

from sqlalchemy import text
from sqlalchemy.orm import Session


def test_database_connectivity(db: Session) -> None:
    """
    Test that the database fixture is properly connected and can run queries.
    """
    result = db.execute(text("SELECT 1")).scalar()
    assert result == 1
