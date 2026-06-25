"""
ETL Configuration System.

Defines dataset-level configuration dataclasses that control how each
source (HMIS, NFHS-5, RHS, Census) is ingested, validated, and loaded.

Every future pipeline instantiates a DatasetConfig to declare:
  - Source metadata (name, type, expected format)
  - Column mappings (which raw column maps to which canonical field)
  - Validation rules specific to that dataset
  - Year range constraints
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SourceType(str, Enum):
    """Supported raw data file formats."""
    CSV = "csv"
    EXCEL = "excel"
    PDF = "pdf"
    JSON = "json"


class MetricCategory(str, Enum):
    """Canonical metric categories from data-dictionary.md."""
    DEMOGRAPHIC = "demographic"
    INFRA = "infra"
    DENSITY = "density"
    DELIVERY = "delivery"
    OUTCOME = "outcome"


@dataclass(frozen=True)
class ColumnMapping:
    """
    Maps a raw source column to its canonical metric key.

    Attributes:
        source_column: The column name as it appears in the raw file.
        metric_key: The canonical metric_name for health_metrics table.
        unit: The unit suffix (count, pct, per_lakh, rate, sq_km, ratio).
        category: The metric category namespace.
        nullable: Whether NULL/missing values are allowed for this column.
        min_value: Optional lower bound for range validation.
        max_value: Optional upper bound for range validation.
    """
    source_column: str
    metric_key: str
    unit: str
    category: MetricCategory
    nullable: bool = False
    min_value: float | None = None
    max_value: float | None = None


@dataclass
class DatasetConfig:
    """
    Configuration for a single ETL dataset source.

    This is the central configuration object that every pipeline
    receives. It controls column discovery, validation thresholds,
    and metadata tagging throughout the Raw → Staging → Curated flow.

    Attributes:
        dataset_name: Canonical identifier (e.g. 'hmis', 'nfhs5', 'rhs', 'census').
        source_type: File format of the raw data.
        district_column: Column name containing district names in the raw file.
        year_column: Column name containing the reporting year.
        year_range: Tuple of (min_year, max_year) for valid year filtering.
        column_mappings: List of ColumnMapping definitions for this dataset.
        required_columns: Columns that must be present in the raw file.
        completeness_threshold: Minimum percentage of districts that must
            report data for the dataset to be considered valid (0.0–100.0).
        description: Human-readable description of the dataset.
        source_url: URL where the raw data can be downloaded.
        extra: Arbitrary key-value pairs for dataset-specific config.
    """
    dataset_name: str
    source_type: SourceType
    district_column: str
    year_column: str | None = None
    year_range: tuple[int, int] = (2000, 2100)
    column_mappings: list[ColumnMapping] = field(default_factory=list)
    required_columns: list[str] = field(default_factory=list)
    completeness_threshold: float = 80.0
    description: str = ""
    source_url: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


from etl.config.hmis_config import hmis_config, HMIS_COLUMN_MAPPINGS
from etl.config.demographics_config import demographics_config
from etl.config.rhs_config import rhs_config, RHS_COLUMN_MAPPINGS

