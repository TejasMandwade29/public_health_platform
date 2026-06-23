"""
Data Validation Framework — Maharashtra Public Health Observatory.

Provides a composable set of validation rules that each ETL pipeline
runs against its staging DataFrame. Every validator returns a list of
ValidationIssue objects that feed into the data_quality_log table.

Validators are designed to be combined:
    results = []
    results += RequiredColumnsValidator(config).validate(df)
    results += MissingValueValidator(config).validate(df)
    results += RangeValidator(config).validate(df)
    ...
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger("etl.validators")


# ---------------------------------------------------------------------------
# Validation Issue
# ---------------------------------------------------------------------------

@dataclass
class ValidationIssue:
    """
    A single validation problem discovered during ETL.

    Maps directly to a data_quality_log row.

    Attributes:
        dataset: Source dataset identifier.
        district_name: District where the issue occurred (None for dataset-wide).
        issue_type: Machine-readable check identifier.
        severity: One of 'info', 'warning', 'error'.
        details: Human-readable description.
        column: The column where the issue was found (optional).
        row_index: The row index in the DataFrame (optional).
    """
    dataset: str
    district_name: str | None
    issue_type: str
    severity: str  # 'info' | 'warning' | 'error'
    details: str
    column: str | None = None
    row_index: int | None = None


# ---------------------------------------------------------------------------
# Base Validator
# ---------------------------------------------------------------------------

class BaseValidator(ABC):
    """Abstract base for all ETL validators."""

    @abstractmethod
    def validate(self, df: Any) -> list[ValidationIssue]:
        """
        Run this validator against a Polars or Pandas-like DataFrame.

        Returns a list of ValidationIssue objects (empty list = all clear).
        """
        ...


# ---------------------------------------------------------------------------
# Concrete Validators
# ---------------------------------------------------------------------------

class RequiredColumnsValidator(BaseValidator):
    """
    Check that all required columns exist in the DataFrame.

    Produces an 'error'-severity issue per missing column.
    """

    def __init__(self, dataset_name: str, required_columns: list[str]) -> None:
        self.dataset_name = dataset_name
        self.required_columns = required_columns

    def validate(self, df: Any) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        df_columns = set(df.columns)
        for col in self.required_columns:
            if col not in df_columns:
                issue = ValidationIssue(
                    dataset=self.dataset_name,
                    district_name=None,
                    issue_type="missing_required_column",
                    severity="error",
                    details=f"Required column '{col}' not found in dataset.",
                    column=col,
                )
                issues.append(issue)
                logger.error(issue.details)
        return issues


class MissingValueValidator(BaseValidator):
    """
    Check for NULL / missing values in specified columns.

    Reports per-column and per-district missing counts.
    Severity escalates based on the percentage of missing values.
    """

    def __init__(
        self,
        dataset_name: str,
        columns_to_check: list[str],
        district_column: str | None = None,
        error_threshold: float = 50.0,
    ) -> None:
        self.dataset_name = dataset_name
        self.columns_to_check = columns_to_check
        self.district_column = district_column
        self.error_threshold = error_threshold

    def validate(self, df: Any) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        total_rows = len(df)
        if total_rows == 0:
            issues.append(ValidationIssue(
                dataset=self.dataset_name,
                district_name=None,
                issue_type="empty_dataset",
                severity="error",
                details="Dataset contains zero rows.",
            ))
            return issues

        for col in self.columns_to_check:
            if col not in df.columns:
                continue
            null_count = df[col].null_count()
            if null_count > 0:
                pct = (null_count / total_rows) * 100
                severity = "error" if pct >= self.error_threshold else "warning"
                issues.append(ValidationIssue(
                    dataset=self.dataset_name,
                    district_name=None,
                    issue_type="missing_value",
                    severity=severity,
                    details=(
                        f"Column '{col}' has {null_count}/{total_rows} "
                        f"missing values ({pct:.1f}%)."
                    ),
                    column=col,
                ))
        return issues


class RangeValidator(BaseValidator):
    """
    Check that numeric columns fall within expected ranges.

    Uses the min_value and max_value from ColumnMapping definitions.
    """

    @dataclass
    class RangeRule:
        column: str
        min_value: float | None = None
        max_value: float | None = None

    def __init__(
        self,
        dataset_name: str,
        rules: list[RangeRule],
        district_column: str | None = None,
    ) -> None:
        self.dataset_name = dataset_name
        self.rules = rules
        self.district_column = district_column

    def validate(self, df: Any) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for rule in self.rules:
            if rule.column not in df.columns:
                continue
            col_data = df[rule.column]

            if rule.min_value is not None:
                violations = df.filter(col_data < rule.min_value)
                if len(violations) > 0:
                    issues.append(ValidationIssue(
                        dataset=self.dataset_name,
                        district_name=None,
                        issue_type="range_violation_below_min",
                        severity="warning",
                        details=(
                            f"Column '{rule.column}': {len(violations)} rows "
                            f"below minimum {rule.min_value}."
                        ),
                        column=rule.column,
                    ))

            if rule.max_value is not None:
                violations = df.filter(col_data > rule.max_value)
                if len(violations) > 0:
                    issues.append(ValidationIssue(
                        dataset=self.dataset_name,
                        district_name=None,
                        issue_type="range_violation_above_max",
                        severity="warning",
                        details=(
                            f"Column '{rule.column}': {len(violations)} rows "
                            f"above maximum {rule.max_value}."
                        ),
                        column=rule.column,
                    ))
        return issues


class DuplicateRecordValidator(BaseValidator):
    """
    Check for duplicate rows based on a key set of columns.

    For health_metrics the uniqueness key is
    (district_id, metric_name, source, year).
    """

    def __init__(
        self,
        dataset_name: str,
        key_columns: list[str],
    ) -> None:
        self.dataset_name = dataset_name
        self.key_columns = key_columns

    def validate(self, df: Any) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        present_keys = [c for c in self.key_columns if c in df.columns]
        if not present_keys:
            return issues

        dup_count = df.select(present_keys).is_duplicated().sum()
        if dup_count > 0:
            issues.append(ValidationIssue(
                dataset=self.dataset_name,
                district_name=None,
                issue_type="duplicate_records",
                severity="error",
                details=(
                    f"{dup_count} duplicate rows detected on key columns "
                    f"{present_keys}."
                ),
            ))
        return issues


class UnknownDistrictValidator(BaseValidator):
    """
    Check that all district values in the DataFrame can be resolved
    to the canonical 36-district list.
    """

    def __init__(
        self,
        dataset_name: str,
        district_column: str,
        canonical_districts: list[str],
    ) -> None:
        self.dataset_name = dataset_name
        self.district_column = district_column
        self.canonical_set = {d.lower() for d in canonical_districts}

    def validate(self, df: Any) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        if self.district_column not in df.columns:
            return issues

        unique_districts = df[self.district_column].unique().to_list()
        for district in unique_districts:
            if district is None:
                issues.append(ValidationIssue(
                    dataset=self.dataset_name,
                    district_name=None,
                    issue_type="null_district",
                    severity="error",
                    details="NULL district name found in dataset.",
                    column=self.district_column,
                ))
            elif str(district).strip().lower() not in self.canonical_set:
                issues.append(ValidationIssue(
                    dataset=self.dataset_name,
                    district_name=str(district),
                    issue_type="unknown_district",
                    severity="warning",
                    details=f"District '{district}' not in canonical list; needs normalization.",
                    column=self.district_column,
                ))
        return issues


class YearRangeValidator(BaseValidator):
    """
    Check that year values fall within the expected range.
    """

    def __init__(
        self,
        dataset_name: str,
        year_column: str,
        min_year: int = 2000,
        max_year: int = 2100,
    ) -> None:
        self.dataset_name = dataset_name
        self.year_column = year_column
        self.min_year = min_year
        self.max_year = max_year

    def validate(self, df: Any) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        if self.year_column not in df.columns:
            return issues

        out_of_range = df.filter(
            (df[self.year_column] < self.min_year)
            | (df[self.year_column] > self.max_year)
        )
        if len(out_of_range) > 0:
            issues.append(ValidationIssue(
                dataset=self.dataset_name,
                district_name=None,
                issue_type="invalid_year",
                severity="error",
                details=(
                    f"{len(out_of_range)} rows have year outside "
                    f"[{self.min_year}, {self.max_year}]."
                ),
                column=self.year_column,
            ))
        return issues


# Canonical metric registry containing all valid metric names in the system
CANONICAL_METRIC_REGISTRY: set[str] = {
    # Demographic Metrics
    "demographic_population_total_count",
    "demographic_population_urban_count",
    "demographic_population_rural_count",
    "demographic_area_sq_km",
    "demographic_population_density_per_sq_km",

    # Raw Infrastructure Metrics
    "infra_sub_center_count",
    "infra_phc_count",
    "infra_chc_count",
    "infra_sub_district_hospital_count",
    "infra_district_hospital_count",
    "infra_public_bed_count",
    "infra_doctor_phc_count",
    "infra_specialist_chc_count",

    # Derived Infrastructure Metrics
    "density_hospital_per_lakh",
    "density_phc_per_lakh",
    "density_chc_per_lakh",
    "density_bed_per_lakh",
    "density_population_per_facility_ratio",

    # Service Delivery Metrics (HMIS mapping output keys)
    "delivery_anc_4_or_more_visits_pct",
    "delivery_institutional_deliveries_pct",
    "delivery_full_immunization_pct",
    "delivery_c_section_pct",
    "delivery_hepb_birth_dose_pct",

    # Individual HMIS metrics mapped during analysis
    "anc_registered",
    "anc_registered_first_trimester",
    "institutional_deliveries_total",
    "immunization_bcg",
    "family_planning_male_sterilization",

    # Health Outcome Metrics (NFHS-5)
    "outcome_infant_mortality_rate",
    "outcome_under_5_mortality_rate",
    "outcome_stunting_under_5_pct",
    "outcome_wasting_under_5_pct",
    "outcome_anemia_pregnant_women_pct",
    "outcome_neonatal_mortality_rate",
}


class MetricRegistryValidator(BaseValidator):
    """
    Check that all metric names in the DataFrame exist in the CANONICAL_METRIC_REGISTRY.

    Produces an 'error'-severity issue per unknown metric.
    According to pipeline requirements, this will hard-fail the pipeline.
    """

    def __init__(self, dataset_name: str, metric_column: str = "metric_name") -> None:
        self.dataset_name = dataset_name
        self.metric_column = metric_column

    def validate(self, df: Any) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        if self.metric_column not in df.columns:
            return issues

        unique_metrics = df[self.metric_column].unique().to_list()
        for metric in unique_metrics:
            if metric not in CANONICAL_METRIC_REGISTRY:
                issue = ValidationIssue(
                    dataset=self.dataset_name,
                    district_name=None,
                    issue_type="unknown_metric",
                    severity="error",
                    details=f"Metric '{metric}' is not registered in the canonical registry.",
                    column=self.metric_column,
                )
                issues.append(issue)
                logger.error(issue.details)
        return issues


