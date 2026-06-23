"""
OutlierFlag model — Records districts with infrastructure-outcome mismatches.

WHY THIS TABLE EXISTS:
  Outlier detection is described as "one of the strongest parts of the project."
  This table stores the results of statistical analysis that identifies:
    - GOOD infrastructure + POOR health outcomes (possible inefficiency)
    - POOR infrastructure + GOOD health outcomes (possible resilience)

  Storing outlier flags (rather than computing on the fly) allows:
  - Fast outlier exploration pages
  - Explanations to be pre-generated and cached
  - Historical tracking as data updates

CONSTRAINTS:
  - outlier_type is restricted to known categories
  - severity must be one of: low, medium, high, critical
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
    func,
)

from app.models.base import Base


class OutlierFlag(Base):
    __tablename__ = "outlier_flags"

    id = Column(Integer, primary_key=True, autoincrement=True)

    district_id = Column(
        Integer, ForeignKey("districts.id", ondelete="CASCADE"), nullable=False,
        comment="FK to districts table"
    )

    year = Column(
        Integer, nullable=False,
        comment="The reporting year for which the outlier was detected"
    )

    # --- Classification ---
    outlier_type = Column(
        String(50), nullable=False,
        comment="Category: 'performance_positive', 'performance_negative', 'data_anomaly', or 'structural_mismatch'"
    )
    severity = Column(
        String(20), nullable=False, default="moderate",
        comment="Severity level: 'moderate', 'severe', 'low', 'medium', 'high', 'critical'"
    )

    # --- Evidence ---
    triggering_index = Column(
        String(50), nullable=False,
        comment="The index that triggered the flag (e.g., 'service_delivery_index')"
    )
    index_value = Column(
        Float, nullable=False,
        comment="The actual value of the index at detection"
    )
    deviation_score = Column(
        Float, nullable=False,
        comment="Statistical deviation score (Modified Z-Score or standard Z-score)"
    )
    confidence_score = Column(
        Float, nullable=False,
        comment="The confidence score of the district data at detection"
    )

    # --- Explanation ---
    explanation = Column(
        Text, nullable=True,
        comment="Human-readable explanation of why this district is flagged"
    )

    # --- Methodology ---
    methodology_version = Column(
        String(20), nullable=False, default="v1.0",
        comment="Version of the outlier detection algorithm"
    )

    # --- Audit ---
    detected_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "outlier_type IN ('performance_positive', 'performance_negative', 'data_anomaly', 'structural_mismatch')",
            name="ck_outlier_type_valid"
        ),
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical', 'moderate', 'severe')",
            name="ck_outlier_severity_valid"
        ),
    )

    def __repr__(self) -> str:
        return f"<OutlierFlag(district_id={self.district_id}, type='{self.outlier_type}', severity='{self.severity}', score={self.deviation_score:.2f})>"

