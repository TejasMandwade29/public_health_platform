"""
DistrictScore model — Computed composite, infrastructure, and service delivery scores per district.

WHY THIS TABLE EXISTS:
  The District Score aggregates physical infrastructure and service delivery metrics
  into actionable indices. Storing computed scores enables:
  - Fast dashboard queries without recalculation
  - Versioned methodology tracking
  - Historical comparison if methodology changes
"""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB

from app.models.base import Base


class DistrictScore(Base):
    __tablename__ = "district_scores"

    id = Column(Integer, primary_key=True, autoincrement=True)

    district_id = Column(
        Integer, ForeignKey("districts.id", ondelete="CASCADE"), nullable=False,
        comment="FK to districts table"
    )
    year = Column(
        Integer, nullable=False,
        comment="Reporting year for computed scores"
    )

    # --- Scores / Indices ---
    service_delivery_index = Column(
        Float, nullable=True,
        comment="Computed Service Delivery Index [0-100]"
    )
    infrastructure_index = Column(
        Float, nullable=True,
        comment="Computed Infrastructure Index [0-100]"
    )
    composite_score = Column(
        Float, nullable=True,
        comment="Overall composite health score [0-100]"
    )

    # --- Ranks ---
    composite_rank = Column(
        Integer, nullable=True,
        comment="Rank among Maharashtra districts (1 = best)"
    )
    service_delivery_rank = Column(
        Integer, nullable=True,
        comment="Rank among districts for SDI (1 = best)"
    )
    infrastructure_rank = Column(
        Integer, nullable=True,
        comment="Rank among districts for Infrastructure (1 = best)"
    )

    # --- Sub-scores / Component scores ---
    component_scores = Column(
        JSONB, nullable=True,
        comment="Detailed JSON representation of sub-scores"
    )

    # --- Confidence ---
    confidence_score = Column(
        Float, nullable=True,
        comment="Confidence adjustment based on completeness [0.0-1.0]"
    )

    # --- Methodology ---
    methodology_version = Column(
        String(20), nullable=False,
        comment="Version tag of the scoring methodology"
    )

    # --- Audit ---
    computed_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "district_id", "year", "methodology_version",
            name="uq_district_score_year_version"
        ),
        CheckConstraint(
            "service_delivery_index >= 0.0 AND service_delivery_index <= 100.0",
            name="ck_sdi_range"
        ),
        CheckConstraint(
            "infrastructure_index >= 0.0 AND infrastructure_index <= 100.0",
            name="ck_infra_range"
        ),
        CheckConstraint(
            "composite_score >= 0.0 AND composite_score <= 100.0",
            name="ck_composite_range"
        ),
        CheckConstraint(
            "composite_rank IS NULL OR (composite_rank >= 1 AND composite_rank <= 36)",
            name="ck_composite_rank_range"
        ),
        CheckConstraint(
            "service_delivery_rank IS NULL OR (service_delivery_rank >= 1 AND service_delivery_rank <= 36)",
            name="ck_sdi_rank_range"
        ),
        CheckConstraint(
            "infrastructure_rank IS NULL OR (infrastructure_rank >= 1 AND infrastructure_rank <= 36)",
            name="ck_infra_rank_range"
        ),
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0.0 AND confidence_score <= 1.0)",
            name="ck_confidence_range"
        ),
        CheckConstraint(
            "year >= 2000 AND year <= 2100",
            name="ck_district_score_year_range"
        ),
    )

    def __repr__(self) -> str:
        return f"<DistrictScore(district_id={self.district_id}, year={self.year}, service_delivery_index={self.service_delivery_index}, service_delivery_rank={self.service_delivery_rank})>"
