from pydantic import BaseModel
from typing import Optional

class OutlierEnhancedResponse(BaseModel):
    district_id: int
    district_name: str
    outlier_type: str
    severity: str
    explanation: Optional[str] = None
    index_value: float
    confidence_score: float

    class Config:
        from_attributes = True
