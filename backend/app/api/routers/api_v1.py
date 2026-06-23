from fastapi import APIRouter

from app.api.routers import health, version, outliers

router = APIRouter()

router.include_router(health.router, tags=["System Health"])
router.include_router(version.router, tags=["System Version"])
router.include_router(outliers.router, tags=["Outliers"])

