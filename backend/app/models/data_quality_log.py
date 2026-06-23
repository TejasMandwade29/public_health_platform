"""
DataQualityLog model — Audit trail for ETL validation checks.

WHY THIS TABLE EXISTS:
  Data quality is a first-class citizen in this platform. Every ETL run
  records which checks passed, warned, or failed per district per source.
  This drives:
  - Confidence badges in the UI ("Data completeness: 85%")
  - The /data-quality API endpoint
  - Informed trust in the analytics outputs

CONSTRAINTS:
  - severity must be one of: info, warning, error
"""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    func,
)

from app.models.base import Base


class DataQualityLog(Base):
    __tablename__ = "data_quality_log"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # --- Context ---
    dataset = Column(
        String(50), nullable=False,
        comment="Source dataset (e.g. 'hmis', 'nfhs5', 'rhs', 'census')"
    )
    district_name = Column(
        String(100), nullable=True,
        comment="District name if the issue is district-specific; NULL for dataset-wide issues"
    )

    # --- Issue ---
    issue_type = Column(
        String(100), nullable=False,
        comment="Machine-readable check identifier (e.g. 'missing_value', 'range_violation', 'name_mismatch')"
    )
    severity = Column(
        String(20), nullable=False, default="warning",
        comment="Issue severity: 'info', 'warning', 'error'"
    )
    details = Column(
        Text, nullable=True,
        comment="Human-readable description of the issue"
    )

    # --- Metrics ---
    completeness_pct = Column(
        Float, nullable=True,
        comment="Percentage of expected fields present [0.0–100.0]"
    )

    # --- Audit ---
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "severity IN ('info', 'warning', 'error')",
            name="ck_dq_severity_valid"
        ),
        CheckConstraint(
            "completeness_pct IS NULL OR (completeness_pct >= 0.0 AND completeness_pct <= 100.0)",
            name="ck_dq_completeness_range"
        ),
    )

    def __repr__(self) -> str:
        return f"<DataQualityLog(dataset='{self.dataset}', issue='{self.issue_type}', severity='{self.severity}')>"
