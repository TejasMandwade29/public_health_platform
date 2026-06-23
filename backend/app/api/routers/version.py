"""
Application version router.
"""

from fastapi import APIRouter

from app.core.constants import APP_NAME, VERSION

router = APIRouter()


@router.get("/version")
def get_version() -> dict[str, str]:
    """
    Return application metadata and current version.
    """
    return {
        "app": APP_NAME,
        "version": VERSION,
    }
