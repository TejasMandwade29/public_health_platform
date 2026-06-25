import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.db import get_db
from app.schemas.scores import DistrictProfileResponse
from app.services.dashboard import get_district_profile, get_district_profile_by_name
from app.core.logging import logger

router = APIRouter()


@router.get("/districts/{id}", response_model=DistrictProfileResponse)
def get_district(
    id: int,
    response: Response,
    year: Optional[int] = Query(None, description="Year for profile scores"),
    db: Session = Depends(get_db)
):
    """
    Retrieve complete profile for a district by its canonical ID.
    Includes metadata, scores, ranks, and flagged outliers.
    """
    start_time = time.perf_counter()
    
    profile = get_district_profile(db, district_id=id, year=year)
    if not profile:
        logger.warning(f"District with ID {id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"District with ID {id} not found"
        )
        
    duration = time.perf_counter() - start_time
    response.headers["X-Response-Time-Ms"] = f"{duration * 1000.0:.2f}"
    
    logger.info(f"Retrieved profile for district {profile.district_name} (ID: {id}) in {duration * 1000.0:.2f}ms")
    return profile


@router.get("/districts/name/{name}", response_model=DistrictProfileResponse)
def get_district_by_name(
    name: str,
    response: Response,
    year: Optional[int] = Query(None, description="Year for profile scores"),
    db: Session = Depends(get_db)
):
    """
    Retrieve complete profile for a district by its name or alias.
    Includes metadata, scores, ranks, and flagged outliers.
    """
    start_time = time.perf_counter()
    
    profile = get_district_profile_by_name(db, name=name, year=year)
    if not profile:
        logger.warning(f"District with name/alias '{name}' not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"District with name/alias '{name}' not found"
        )
        
    duration = time.perf_counter() - start_time
    response.headers["X-Response-Time-Ms"] = f"{duration * 1000.0:.2f}"
    
    logger.info(f"Retrieved profile for district {profile.district_name} (Name: {name}) in {duration * 1000.0:.2f}ms")
    return profile

