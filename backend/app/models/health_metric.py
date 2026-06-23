"""
HealthMetric model — EAV-style storage for district-level health indicators.

WHY THIS TABLE EXISTS:
  Different data sources (HMIS, NFHS-5, RHS, Census) provide dozens of different
  metrics per district. An EAV (Entity-Attribute-Value) design lets us add new
  metrics without schema migrations — critical when integrating messy government
  datasets where the column set isn't fixed.

WHY EAV OVER WIDE TABLE:
  With ~50 metric types across 4 sources × 36 districts ≈ 7,200 rows max,
  query performance is irrelevant. EAV gives us flexibility to add new metrics
  during ETL development without touching the schema.

CONSTRAINTS:
  - (district_id, metric_name, source, year) is unique — prevents duplicate loads
  - confidence_score is bounded [0.0, 1.0]
  - year must be a plausible range
"""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)

from app.models.base import Base


class HealthMetric(Base):
    __tablename__ = "health_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)

    district_id = Column(
        Integer, ForeignKey("districts.id", ondelete="CASCADE"), nullable=False,
        comment="FK to districts table"
    )

    # --- Metric identity ---
    metric_name = Column(
        String(100), nullable=False,
        comment="Machine-readable metric key (e.g. 'phc_count', 'institutional_delivery_pct')"
    )
    metric_value = Column(
        Float, nullable=True,
        comment="Numeric value of the metric; NULL if data is missing"
    )
    unit = Column(
        String(50), nullable=True,
        comment="Unit of measurement (e.g. 'count', 'per_lakh', 'percent')"
    )

    # --- Provenance ---
    source = Column(
        String(50), nullable=False,
        comment="Data source identifier (e.g. 'hmis', 'nfhs5', 'rhs', 'census')"
    )
    year = Column(
        Integer, nullable=False,
        comment="Reporting year or start year of the reporting period"
    )

    # --- Quality ---
    confidence_score = Column(
        Float, nullable=True, default=1.0,
        comment="Data quality confidence [0.0 – 1.0]; 1.0 = fully reliable"
    )

    # --- Audit ---
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "district_id", "metric_name", "source", "year",
            name="uq_health_metric_per_district_source_year"
        ),
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0.0 AND confidence_score <= 1.0)",
            name="ck_health_metric_confidence_range"
        ),
        CheckConstraint(
            "year >= 2000 AND year <= 2100",
            name="ck_health_metric_year_range"
        ),
    )

    def __repr__(self) -> str:
        return f"<HealthMetric(district_id={self.district_id}, metric='{self.metric_name}', value={self.metric_value})>"
