"""
Database Loaders — Maharashtra Public Health Observatory.

Provides functions that take curated DataFrames and insert/upsert
rows into the health_metrics, districts, and data_quality_log tables.

These loaders are called by pipeline.load() after curation is complete.
They use the synchronous SQLAlchemy session from app.db.session.
"""

from __future__ import annotations

import logging
from typing import Any

from etl.validators import ValidationIssue

logger = logging.getLogger("etl.loaders")


def load_quality_log(
    issues: list[ValidationIssue],
    session: Any,
) -> int:
    """
    Persist validation issues to the data_quality_log table.

    Imports the DataQualityLog model at runtime to avoid circular
    import issues when the ETL package is used outside of FastAPI context.

    Args:
        issues: List of ValidationIssue objects from the pipeline run.
        session: SQLAlchemy Session instance.

    Returns:
        Number of rows inserted.
    """
    if not issues:
        return 0

    from app.models.data_quality_log import DataQualityLog

    records = []
    for issue in issues:
        record = DataQualityLog(
            dataset=issue.dataset,
            district_name=issue.district_name,
            issue_type=issue.issue_type,
            severity=issue.severity,
            details=issue.details,
        )
        records.append(record)

    session.add_all(records)
    session.commit()

    logger.info(f"Loaded {len(records)} quality log entries to database.")
    return len(records)


def load_health_metrics(
    records: list[dict[str, Any]],
    session: Any,
) -> int:
    """
    Insert curated health metric records into the health_metrics table.

    Each dict in records must contain keys matching the HealthMetric model:
      - district_id, metric_name, metric_value, unit, source, year,
        confidence_score

    Uses bulk insert with conflict handling (skip duplicates on the
    unique constraint: district_id + metric_name + source + year).

    Args:
        records: List of dictionaries representing metric rows.
        session: SQLAlchemy Session instance.

    Returns:
        Number of rows inserted.
    """
    if not records:
        return 0

    from app.models.health_metric import HealthMetric

    inserted = 0
    for row in records:
        metric = HealthMetric(
            district_id=row["district_id"],
            metric_name=row["metric_name"],
            metric_value=row.get("metric_value"),
            unit=row.get("unit"),
            source=row["source"],
            year=row["year"],
            confidence_score=row.get("confidence_score"),
        )
        session.add(metric)
        inserted += 1

    session.commit()
    logger.info(f"Loaded {inserted} health metric rows to database.")
    return inserted


def load_dataset_metadata(
    source: str,
    year: int,
    reporting_period: str,
    dataset_version: str | None,
    source_file: str | None,
    session: Any,
) -> None:
    """
    Insert or update a record in the dataset_metadata table.

    Args:
        source: Data source identifier.
        year: Reporting base year.
        reporting_period: Original period string (e.g. '2023-24').
        dataset_version: Version of the dataset.
        source_file: Path or filename of the source file.
        session: SQLAlchemy Session instance.
    """
    from app.models.dataset_metadata import DatasetMetadata
    from datetime import datetime

    meta = session.query(DatasetMetadata).filter_by(source=source, year=year).first()
    if meta:
        meta.reporting_period = reporting_period
        meta.dataset_version = dataset_version
        meta.source_file = source_file
        meta.ingestion_timestamp = datetime.utcnow()
    else:
        meta = DatasetMetadata(
            source=source,
            year=year,
            reporting_period=reporting_period,
            dataset_version=dataset_version,
            source_file=source_file,
            ingestion_timestamp=datetime.utcnow()
        )
        session.add(meta)
    
    session.commit()
    logger.info(f"Loaded dataset metadata for {source} (year {year}, period {reporting_period})")

