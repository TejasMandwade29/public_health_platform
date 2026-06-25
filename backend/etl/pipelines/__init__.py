"""
Base ETL Pipeline — Maharashtra Public Health Observatory.

Defines the abstract BasePipeline class that all dataset-specific
pipelines (HMIS, NFHS-5, RHS, Census) must inherit from.

The pipeline enforces the Raw → Staging → Curated → Load flow
through template method pattern.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from etl.config import DatasetConfig
from etl.normalizers import DistrictNormalizer
from etl.quality import QualityEngine
from etl.utils import ETLRunLogger
from etl.validators import ValidationIssue

logger = logging.getLogger("etl.pipelines")


class BasePipeline(ABC):
    """
    Abstract base class for ETL pipelines.

    Each dataset pipeline subclass must implement:
      - extract():   Read raw data files → raw DataFrame
      - transform(): Clean & normalize   → staging DataFrame
      - curate():    Apply canonical naming, confidence scores → curated DataFrame

    The base class provides:
      - run():       Orchestrates the full pipeline with logging, validation,
                     and quality scoring.
      - validate():  Runs composable validators against a DataFrame.
      - Common instances of DistrictNormalizer and QualityEngine.

    Usage (future HMIS example):
        class HMISPipeline(BasePipeline):
            def extract(self) -> pl.DataFrame:
                ...
            def transform(self, raw_df) -> pl.DataFrame:
                ...
            def curate(self, staged_df) -> pl.DataFrame:
                ...

        pipeline = HMISPipeline(config=hmis_config)
        pipeline.run()
    """

    def __init__(self, config: DatasetConfig) -> None:
        self.config = config
        self.normalizer = DistrictNormalizer()
        self.quality_engine = QualityEngine()

    def run(self) -> None:
        """
        Execute the full ETL pipeline:
          1. Extract (raw)
          2. Validate raw data
          3. Transform (staging)
          4. Curate (analytics-ready)
          5. Load (to database)
        """
        with ETLRunLogger(self.config.dataset_name) as run:
            # --- Extract ---
            logger.info(f"[{self.config.dataset_name}] Phase: EXTRACT")
            raw_df = self.extract()
            run.stats.rows_raw = len(raw_df)

            # --- Validate raw ---
            logger.info(f"[{self.config.dataset_name}] Phase: VALIDATE")
            issues = self.validate(raw_df)
            run.log_validation_issues(issues)

            # Check for blocking errors
            error_count = sum(1 for i in issues if i.severity == "error")
            if error_count > 0:
                logger.error(
                    f"[{self.config.dataset_name}] {error_count} blocking errors "
                    f"found. Proceeding with warnings only."
                )

            # --- Transform (staging) ---
            logger.info(f"[{self.config.dataset_name}] Phase: TRANSFORM")
            staged_df = self.transform(raw_df)
            run.stats.rows_staged = len(staged_df)

            # --- Curate ---
            logger.info(f"[{self.config.dataset_name}] Phase: CURATE")
            curated_df = self.curate(staged_df)
            run.stats.rows_curated = len(curated_df)

            # --- Load ---
            logger.info(f"[{self.config.dataset_name}] Phase: LOAD")
            rows_loaded = self.load(curated_df)
            run.stats.rows_loaded = rows_loaded

    @abstractmethod
    def extract(self) -> Any:
        """
        Read raw source data files and return a DataFrame.

        Subclasses read from the raw/ layer (CSV, Excel, PDF parsing).
        The raw data must NOT be modified — only read.
        """
        ...

    def validate(self, df: Any) -> list[ValidationIssue]:
        """
        Run the standard set of validators against a DataFrame.

        Subclasses can override this to add dataset-specific validators.
        """
        from etl.validators import (
            RequiredColumnsValidator,
            MissingValueValidator,
            UnknownDistrictValidator,
            YearRangeValidator,
        )
        from etl.normalizers import CANONICAL_DISTRICTS

        issues: list[ValidationIssue] = []

        # Required columns
        if self.config.required_columns:
            issues += RequiredColumnsValidator(
                self.config.dataset_name,
                self.config.required_columns,
            ).validate(df)

        # Missing values on metric columns
        metric_columns = [m.source_column for m in self.config.column_mappings]
        if metric_columns:
            issues += MissingValueValidator(
                self.config.dataset_name,
                metric_columns,
                district_column=self.config.district_column,
            ).validate(df)

        # Unknown districts
        issues += UnknownDistrictValidator(
            self.config.dataset_name,
            self.config.district_column,
            CANONICAL_DISTRICTS,
        ).validate(df)

        # Year range
        if self.config.year_column:
            min_y, max_y = self.config.year_range
            issues += YearRangeValidator(
                self.config.dataset_name,
                self.config.year_column,
                min_year=min_y,
                max_year=max_y,
            ).validate(df)

        return issues

    @abstractmethod
    def transform(self, raw_df: Any) -> Any:
        """
        Clean and normalize raw data into staging format.

        Responsibilities:
          - Column renaming / selection
          - Data type conversion
          - Missing value handling
          - District name normalization
        """
        ...

    @abstractmethod
    def curate(self, staged_df: Any) -> Any:
        """
        Produce analytics-ready dataset from staged data.

        Responsibilities:
          - Map to canonical metric keys
          - Assign confidence scores
          - Final validation pass
        """
        ...

    def load(self, curated_df: Any) -> int:
        """
        Load curated data into the database.

        Default implementation is a no-op placeholder.
        Subclasses or the loaders module will implement actual inserts.

        Returns:
            Number of rows loaded.
        """
        logger.info(
            f"[{self.config.dataset_name}] Load not implemented. "
            f"{len(curated_df)} rows ready for loading."
        )
        return 0


from etl.pipelines.hmis import HMISPipeline
from etl.pipelines.demographics import DemographicsPipeline


