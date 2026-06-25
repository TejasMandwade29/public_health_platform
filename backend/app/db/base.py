"""
Database base imports.

Imports DeclarativeBase and all models to ensure metadata registration.
"""

from app.models.base import Base
from app.models.district import District
from app.models.health_metric import HealthMetric
from app.models.district_score import DistrictScore
from app.models.outlier_flag import OutlierFlag
from app.models.data_quality_log import DataQualityLog
from app.models.dataset_metadata import DatasetMetadata
from app.models.district_demographic import DistrictDemographic

__all__ = [
    "Base",
    "District",
    "HealthMetric",
    "DistrictScore",
    "OutlierFlag",
    "DataQualityLog",
    "DatasetMetadata",
    "DistrictDemographic",
]
