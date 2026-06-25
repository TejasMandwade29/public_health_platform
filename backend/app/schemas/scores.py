from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class ScoreResponse(BaseModel):
    district_id: int
    district_name: str
    service_delivery_index: Optional[float] = None
    infrastructure_index: Optional[float] = None
    composite_score: Optional[float] = None
    service_delivery_rank: Optional[int] = None
    infrastructure_rank: Optional[int] = None
    composite_rank: Optional[int] = None
    confidence_score: Optional[float] = None

    class Config:
        from_attributes = True


class OutlierProfileResponse(BaseModel):
    outlier_type: str
    severity: str
    explanation: Optional[str] = None
    index_value: float
    confidence_score: float

    class Config:
        from_attributes = True


class DistrictProfileResponse(BaseModel):
    # District Metadata
    district_id: int
    district_name: str
    district_code: str
    state_name: str
    population: Optional[int] = None
    area_sq_km: Optional[float] = None
    
    # Scores
    service_delivery_index: Optional[float] = None
    infrastructure_index: Optional[float] = None
    composite_score: Optional[float] = None
    
    # Ranks
    composite_rank: Optional[int] = None
    service_delivery_rank: Optional[int] = None
    infrastructure_rank: Optional[int] = None
    
    # Details & Outliers
    component_scores: Optional[Dict[str, Any]] = None
    outlier_flags: List[OutlierProfileResponse] = []
    confidence_score: Optional[float] = None
    methodology_version: str

    class Config:
        from_attributes = True
