"""
Application configuration using Pydantic Settings.

Reads environment variables with defaults for local development.
All database credentials, ports, and hostnames are externalized.
"""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration validated at startup."""

    # --- Environment ---
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # --- Database ---
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres_secure_password_dev"
    POSTGRES_HOST: str = "db"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "health_observatory"

    @property
    def database_url(self) -> str:
        """Construct the synchronous SQLAlchemy database URL."""
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # --- Backend ---
    BACKEND_PORT: int = 8000
    BACKEND_HOST: str = "0.0.0.0"
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:8000"

    # --- Frontend ---
    FRONTEND_PORT: int = 3000
    NEXT_PUBLIC_API_URL: str = "http://localhost:8000/api/v1"

    model_config = {
        "env_file": os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env")
        ),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache()
def get_settings() -> Settings:
    """Return a cached singleton of the application settings."""
    return Settings()
