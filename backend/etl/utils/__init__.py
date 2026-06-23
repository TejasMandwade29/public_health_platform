"""
ETL Logging Framework — Maharashtra Public Health Observatory.

Provides structured ETL pipeline run tracking on top of the core
application logger. Each pipeline run creates an ETLRunLogger that
accumulates metrics (rows processed, validation failures, quality
warnings, duration) and flushes them as a structured summary at
the end of the pipeline run.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

from etl.validators import ValidationIssue

logger = logging.getLogger("etl")


@dataclass
class ETLRunStats:
    """
    Accumulated statistics for a single ETL pipeline run.

    Attributes:
        dataset: Source dataset identifier.
        rows_raw: Number of rows read from the raw file.
        rows_staged: Number of rows after staging (cleaning).
        rows_curated: Number of rows after curation (final).
        rows_loaded: Number of rows written to the database.
        validation_errors: Count of 'error'-severity issues.
        validation_warnings: Count of 'warning'-severity issues.
        districts_matched: Number of districts successfully normalized.
        districts_unresolved: Number of districts that could not be resolved.
        mean_confidence: Mean record-level confidence score.
        duration_seconds: Total pipeline runtime in seconds.
        issues: All ValidationIssue objects collected during the run.
    """
    dataset: str = ""
    rows_raw: int = 0
    rows_staged: int = 0
    rows_curated: int = 0
    rows_loaded: int = 0
    validation_errors: int = 0
    validation_warnings: int = 0
    districts_matched: int = 0
    districts_unresolved: int = 0
    mean_confidence: float = 0.0
    duration_seconds: float = 0.0
    issues: list[ValidationIssue] = field(default_factory=list)


class ETLRunLogger:
    """
    Context manager that tracks and logs an ETL pipeline run.

    Usage:
        with ETLRunLogger("hmis") as run:
            run.stats.rows_raw = 36
            # ... do ETL work ...
            run.log_validation_issues(issues)
            run.stats.rows_loaded = 34

        # On exit, a structured summary is logged automatically.
    """

    def __init__(self, dataset: str) -> None:
        self.dataset = dataset
        self.stats = ETLRunStats(dataset=dataset)
        self._start_time: float = 0.0

    def __enter__(self) -> ETLRunLogger:
        self._start_time = time.perf_counter()
        logger.info(f"ETL pipeline started for dataset: {self.dataset}")
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.stats.duration_seconds = round(
            time.perf_counter() - self._start_time, 2
        )

        if exc_type is not None:
            logger.error(
                f"ETL pipeline FAILED for '{self.dataset}' "
                f"after {self.stats.duration_seconds}s: {exc_val}",
                exc_info=True,
            )
        else:
            self._log_summary()

    def log_validation_issues(self, issues: list[ValidationIssue]) -> None:
        """Absorb validation issues and update error/warning counters."""
        self.stats.issues.extend(issues)
        for issue in issues:
            if issue.severity == "error":
                self.stats.validation_errors += 1
                logger.error(
                    f"[{self.dataset}] VALIDATION ERROR: {issue.issue_type} — "
                    f"{issue.details}"
                )
            elif issue.severity == "warning":
                self.stats.validation_warnings += 1
                logger.warning(
                    f"[{self.dataset}] VALIDATION WARNING: {issue.issue_type} — "
                    f"{issue.details}"
                )
            else:
                logger.info(
                    f"[{self.dataset}] VALIDATION INFO: {issue.issue_type} — "
                    f"{issue.details}"
                )

    def _log_summary(self) -> None:
        """Log a structured summary of the ETL run."""
        s = self.stats
        summary_lines = [
            f"ETL pipeline completed for '{s.dataset}'",
            f"  Duration:              {s.duration_seconds}s",
            f"  Rows (raw):            {s.rows_raw}",
            f"  Rows (staged):         {s.rows_staged}",
            f"  Rows (curated):        {s.rows_curated}",
            f"  Rows (loaded):         {s.rows_loaded}",
            f"  Validation errors:     {s.validation_errors}",
            f"  Validation warnings:   {s.validation_warnings}",
            f"  Districts matched:     {s.districts_matched}",
            f"  Districts unresolved:  {s.districts_unresolved}",
            f"  Mean confidence:       {s.mean_confidence:.2f}",
        ]
        logger.info("\n".join(summary_lines))
