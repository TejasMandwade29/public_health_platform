"""
DistrictDemographic model — Holds temporal population figures per district per year.

WHY THIS TABLE EXISTS:
  Population is temporal and changes annually. Storing it here, rather than as a
  static attribute on the districts table, allows the observatory to run historical
  health metrics against correct population denominators.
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

from app.models.base import Base


class DistrictDemographic(Base):
    __tablename__ = "district_demographics"

    id = Column(Integer, primary_key=True, autoincrement=True)

    district_id = Column(
        Integer, ForeignKey("districts.id", ondelete="CASCADE"), nullable=False,
        comment="FK to districts table"
    )
    year = Column(
        Integer, nullable=False,
        comment="The year of the population estimate"
    )
    population = Column(
        Integer, nullable=False,
        comment="Absolute population count"
    )
    source = Column(
        String(50), nullable=False,
        comment="Source identifier (e.g. 'projection', 'aadhaar', 'census_extrapolated', 'census_2011_raw')"
    )
    source_reference = Column(
        String(255), nullable=False,
        comment="Specific publication or document reference (e.g. 'RGI 2020 Report')"
    )
    confidence = Column(
        Float, nullable=False,
        comment="Confidence/reliability score [0.0-1.0]"
    )

    # --- Audit ---
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(),
        onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "district_id", "year",
            name="uq_district_demographics_district_year"
        ),
        CheckConstraint(
            "year >= 2000 AND year <= 2100",
            name="ck_demographics_year_range"
        ),
        CheckConstraint(
            "population > 0",
            name="ck_demographics_population_positive"
        ),
        CheckConstraint(
            "confidence >= 0.0 AND confidence <= 1.0",
            name="ck_demographics_confidence_range"
        ),
    )

    def __repr__(self) -> str:
        return f"<DistrictDemographic(district_id={self.district_id}, year={self.year}, population={self.population})>"
