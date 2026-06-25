import time
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from typing import Dict, Any

from app.api.dependencies.db import get_db
from app.services.dashboard import get_geojson_collection
from app.core.logging import logger

router = APIRouter()


@router.get("/geojson", response_model=Dict[str, Any])
def get_geojson(
    response: Response,
    year: int = Query(2023, description="Year for which to fetch scores to attach to GeoJSON properties"),
    db: Session = Depends(get_db)
):
    """
    Retrieve GeoJSON FeatureCollection for Maharashtra districts (exactly 34 polygons),
    with aggregated score properties attached.
    """
    start_time = time.perf_counter()
    
    geojson_data = get_geojson_collection(db, year=year)
    
    duration = time.perf_counter() - start_time
    response.headers["X-Response-Time-Ms"] = f"{duration * 1000.0:.2f}"
    
    logger.info(f"Retrieved GeoJSON (34 features) with score bindings in {duration * 1000.0:.2f}ms")
    return geojson_data
