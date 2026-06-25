from fastapi import APIRouter

from app.api.routers import health, version, outliers, scores, districts, geojson

router = APIRouter()

router.include_router(health.router, tags=["System Health"])
router.include_router(version.router, tags=["System Version"])
router.include_router(outliers.router, tags=["Outliers"])
router.include_router(scores.router, tags=["Scores"])
router.include_router(districts.router, tags=["Districts"])
router.include_router(geojson.router, tags=["GeoJSON"])
