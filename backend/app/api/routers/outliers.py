import time
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.dependencies.db import get_db
from app.schemas.outliers import OutlierEnhancedResponse
from app.services.dashboard import get_outliers_list
from app.core.logging import logger

router = APIRouter()


@router.get("/outliers", response_model=List[OutlierEnhancedResponse])
def get_outliers(
    response: Response,
    year: Optional[int] = Query(None, description="Filter by reporting year"),
    outlier_type: Optional[str] = Query(None, description="Filter by type: e.g. performance_positive, performance_negative, data_anomaly, structural_mismatch"),
    severity: Optional[str] = Query(None, description="Filter by severity: e.g. moderate, severe, low, medium, high, critical"),
    triggering_index: Optional[str] = Query(None, description="Filter by triggering index: e.g. service_delivery_index"),
    db: Session = Depends(get_db)
):
    """
    Retrieve statistical outliers (infrastructure-outcome mismatches and data anomalies).
    Supports filtering by year, type, severity, and triggering index.
    """
    start_time = time.perf_counter()
    
    results = get_outliers_list(
        db,
        year=year,
        outlier_type=outlier_type,
        severity=severity,
        triggering_index=triggering_index
    )
    
    duration = time.perf_counter() - start_time
    response.headers["X-Response-Time-Ms"] = f"{duration * 1000.0:.2f}"
    
    logger.info(f"Retrieved {len(results)} outliers in {duration * 1000.0:.2f}ms")
    return results
