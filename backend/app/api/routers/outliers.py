from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.api.dependencies.db import get_db
from app.models.outlier_flag import OutlierFlag
from app.models.district import District

router = APIRouter()


class OutlierResponse(BaseModel):
    id: int
    district_id: int
    district_name: str
    year: int
    outlier_type: str
    severity: str
    triggering_index: str
    index_value: float
    deviation_score: float
    confidence_score: float
    explanation: Optional[str]
    detected_at: datetime

    class Config:
        from_attributes = True


@router.get("/outliers", response_model=List[OutlierResponse])
def get_outliers(
    year: Optional[int] = Query(None, description="Filter by reporting year"),
    outlier_type: Optional[str] = Query(None, description="Filter by type: e.g. performance_positive, performance_negative, data_anomaly"),
    severity: Optional[str] = Query(None, description="Filter by severity: e.g. moderate, severe"),
    triggering_index: Optional[str] = Query(None, description="Filter by triggering index: e.g. service_delivery_index"),
    db: Session = Depends(get_db)
):
    """
    Retrieve statistical outliers. Can be filtered by year, type, severity, and triggering index.
    """
    query = db.query(OutlierFlag, District.district_name).join(
        District, OutlierFlag.district_id == District.id
    )

    if year is not None:
        query = query.filter(OutlierFlag.year == year)
    if outlier_type is not None:
        query = query.filter(OutlierFlag.outlier_type == outlier_type)
    if severity is not None:
        query = query.filter(OutlierFlag.severity == severity)
    if triggering_index is not None:
        query = query.filter(OutlierFlag.triggering_index == triggering_index)

    results = query.all()

    outlier_list = []
    for flag, district_name in results:
        outlier_list.append(
            OutlierResponse(
                id=flag.id,
                district_id=flag.district_id,
                district_name=district_name,
                year=flag.year,
                outlier_type=flag.outlier_type,
                severity=flag.severity,
                triggering_index=flag.triggering_index,
                index_value=flag.index_value,
                deviation_score=flag.deviation_score,
                confidence_score=flag.confidence_score,
                explanation=flag.explanation,
                detected_at=flag.detected_at
            )
        )

    return outlier_list
