"""
FastAPI application entrypoint.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.constants import APP_NAME, API_V1_STR
from app.core.logging import setup_logging, LoggingMiddleware, logger
from app.api.routers.api_v1 import router as api_v1_router

# Configure logging at startup
setup_logging()

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Manage application lifecycle events (startup and shutdown).
    """
    logger.info(f"Starting {APP_NAME} in {settings.ENVIRONMENT} environment.")
    yield
    logger.info(f"Shutting down {APP_NAME}.")


app = FastAPI(
    title=APP_NAME,
    description="Geospatial public-health analytics platform for Maharashtra.",
    version="0.1.0",
    lifespan=lifespan,
)

# Setup CORS middleware
origins = [
    origin.strip()
    for origin in settings.ALLOWED_ORIGINS.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add logging middleware to record request duration and status
app.add_middleware(LoggingMiddleware)

# Mount versioned API routes
app.include_router(api_v1_router, prefix=API_V1_STR)
