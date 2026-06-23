"""
EtlRun model — Tracks execution metadata for ETL pipeline runs.

WHY THIS TABLE EXISTS:
  To track dataset lineage, execution status (running, success, failed),
  row counts, execution times, and errors. This helps detect duplicate runs
  and audits pipeline performance.
"""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Integer,
    String,
    Text,
    func,
)

from app.models.base import Base


class EtlRun(Base):
    __tablename__ = "etl_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)

    dataset = Column(
        String(50), nullable=False,
        comment="Source dataset identifier (e.g. 'hmis', 'nfhs5', 'rhs', 'census')"
    )
    year = Column(
        Integer, nullable=False,
        comment="Reporting year processed"
    )
    file_name = Column(
        String(255), nullable=False,
        comment="Name of the file processed"
    )
    status = Column(
        String(20), nullable=False, default="running",
        comment="Execution status: 'running', 'success', 'failed'"
    )
    rows_extracted = Column(
        Integer, nullable=True,
        comment="Number of rows read from raw source"
    )
    rows_loaded = Column(
        Integer, nullable=True,
        comment="Number of rows loaded into target tables"
    )
    started_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
        comment="Timestamp when pipeline execution started"
    )
    completed_at = Column(
        DateTime(timezone=True), nullable=True,
        comment="Timestamp when pipeline execution finished"
    )
    error_message = Column(
        Text, nullable=True,
        comment="Error message / traceback if execution failed"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('running', 'success', 'failed')",
            name="ck_etl_run_status_valid"
        ),
        CheckConstraint(
            "year >= 2000 AND year <= 2100",
            name="ck_etl_run_year_range"
        ),
    )

    def __repr__(self) -> str:
        return f"<EtlRun(id={self.id}, dataset='{self.dataset}', status='{self.status}', year={self.year})>"
