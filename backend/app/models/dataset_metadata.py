"""
DatasetMetadata model — Stores metadata for each dataset (source, year).

This table holds information about the reporting periods, dataset versions,
source file names, and ingestion timestamps.
"""

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    String,
    func,
)

from app.models.base import Base


class DatasetMetadata(Base):
    __tablename__ = "dataset_metadata"

    source = Column(
        String(50), primary_key=True,
        comment="Data source identifier (e.g. 'hmis', 'nfhs5', 'rhs', 'census')"
    )
    year = Column(
        Integer, primary_key=True,
        comment="Base reporting year (e.g. 2023)"
    )
    reporting_period = Column(
        String(50), nullable=False,
        comment="Original string representing the fiscal year or reporting period (e.g. '2023-24')"
    )
    dataset_version = Column(
        String(50), nullable=True,
        comment="Version of the dataset"
    )
    source_file = Column(
        String(255), nullable=True,
        comment="Name or path of the source file ingested"
    )
    ingestion_timestamp = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
        comment="Timestamp when the dataset was ingested"
    )

    def __repr__(self) -> str:
        return f"<DatasetMetadata(source='{self.source}', year={self.year}, period='{self.reporting_period}')>"
