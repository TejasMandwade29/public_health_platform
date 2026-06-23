"""
Declarative base for all ORM models.

Separated into its own module to avoid circular imports:
    models import Base from here
    alembic env.py imports Base.metadata from here
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models in the application."""
    pass
