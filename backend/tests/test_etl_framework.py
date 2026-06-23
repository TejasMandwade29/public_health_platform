"""
Unit tests for the ETL Validation and Quality engines.
"""

import sys
from pathlib import Path
import polars as pl

# Ensure the backend directory is on the Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from etl.validators import (
    RequiredColumnsValidator,
    MissingValueValidator,
    RangeValidator,
    DuplicateRecordValidator,
    UnknownDistrictValidator,
    YearRangeValidator,
    ValidationIssue,
)
from etl.quality import QualityEngine, ConfidenceTier
from etl.normalizers import NormalizationResult


class TestValidationFramework:
    """Test suite for validators in etl.validators."""

    def test_required_columns_validator(self) -> None:
        df = pl.DataFrame({"col1": [1, 2], "col2": [3, 4]})
        validator = RequiredColumnsValidator(
            dataset_name="test_ds", required_columns=["col1", "col3"]
        )
        issues = validator.validate(df)
        assert len(issues) == 1
        assert issues[0].issue_type == "missing_required_column"
        assert issues[0].column == "col3"
        assert issues[0].severity == "error"

    def test_missing_value_validator(self) -> None:
        df = pl.DataFrame({"col1": [1, None, 3, None], "col2": [5, 6, 7, 8]})
        validator = MissingValueValidator(
            dataset_name="test_ds",
            columns_to_check=["col1", "col2"],
            error_threshold=40.0,
        )
        issues = validator.validate(df)
        assert len(issues) == 1
        assert issues[0].issue_type == "missing_value"
        # 2 out of 4 is 50%, which is >= error_threshold of 40%
        assert issues[0].severity == "error"

        # Test threshold below warning level
        validator_high_thresh = MissingValueValidator(
            dataset_name="test_ds",
            columns_to_check=["col1"],
            error_threshold=60.0,
        )
        issues_high = validator_high_thresh.validate(df)
        assert len(issues_high) == 1
        assert issues_high[0].severity == "warning"

    def test_range_validator(self) -> None:
        df = pl.DataFrame({"col1": [10, -5, 120, 50]})
        rules = [
            RangeValidator.RangeRule(column="col1", min_value=0, max_value=100)
        ]
        validator = RangeValidator(dataset_name="test_ds", rules=rules)
        issues = validator.validate(df)
        # One below min (-5), one above max (120)
        assert len(issues) == 2
        issue_types = {issue.issue_type for issue in issues}
        assert "range_violation_below_min" in issue_types
        assert "range_violation_above_max" in issue_types

    def test_duplicate_record_validator(self) -> None:
        df = pl.DataFrame(
            {
                "district_id": [1, 2, 1, 2],
                "year": [2020, 2020, 2020, 2021],
                "val": [10, 20, 30, 40],
            }
        )
        validator = DuplicateRecordValidator(
            dataset_name="test_ds", key_columns=["district_id", "year"]
        )
        issues = validator.validate(df)
        assert len(issues) == 1
        assert issues[0].issue_type == "duplicate_records"

    def test_unknown_district_validator(self) -> None:
        df = pl.DataFrame({"district": ["Pune", "Mumbai City", "InvalidDistrict"]})
        validator = UnknownDistrictValidator(
            dataset_name="test_ds",
            district_column="district",
            canonical_districts=["Pune", "Mumbai City"],
        )
        issues = validator.validate(df)
        assert len(issues) == 1
        assert issues[0].issue_type == "unknown_district"
        assert issues[0].district_name == "InvalidDistrict"

    def test_year_range_validator(self) -> None:
        df = pl.DataFrame({"year": [1999, 2005, 2101]})
        validator = YearRangeValidator(
            dataset_name="test_ds", year_column="year", min_year=2000, max_year=2100
        )
        issues = validator.validate(df)
        assert len(issues) == 1
        assert issues[0].issue_type == "invalid_year"


class TestQualityEngine:
    """Test suite for the QualityEngine score calculations."""

    def setup_method(self) -> None:
        self.engine = QualityEngine()

    def test_score_perfect_record(self) -> None:
        norm_res = NormalizationResult(
            original="Pune",
            canonical="Pune",
            confidence=1.0,
            method="exact_match",
            matched=True,
        )
        assessment = self.engine.score_record(
            missing_fields=0,
            normalization_result=norm_res,
            range_violations=0,
            is_duplicate=False,
        )
        assert assessment.confidence_score == 1.0
        assert assessment.tier == ConfidenceTier.HIGH
        assert "Complete record, no issues" in assessment.factors

    def test_score_record_with_penalties(self) -> None:
        # Tier 3 fuzzy normalisation result (penalty = -0.30)
        norm_res = NormalizationResult(
            original="Pun",
            canonical="Pune",
            confidence=0.8,
            method="fuzzy_match",
            matched=True,
        )
        # Duplicate = True (penalty = -0.20)
        # Range violation = 1 (penalty = -0.10)
        # Missing fields = 1 (penalty = -0.15)
        # Total deduction = 0.30 + 0.20 + 0.10 + 0.15 = 0.75
        # Expected score = 1.0 - 0.75 = 0.25
        assessment = self.engine.score_record(
            missing_fields=1,
            normalization_result=norm_res,
            range_violations=1,
            is_duplicate=True,
        )
        assert assessment.confidence_score == 0.25
        assert assessment.tier == ConfidenceTier.LOW
        assert len(assessment.factors) == 4

    def test_score_dataset_aggregate(self) -> None:
        # Record scores mean: 0.90
        # District completeness: 18/36 = 50%
        # Expected composite: 0.7 * 0.90 + 0.3 * 0.50 = 0.63 + 0.15 = 0.78 (MEDIUM tier)
        assessment = self.engine.score_dataset(
            record_scores=[0.9, 0.9, 0.9],
            validation_issues=[],
            total_expected_districts=36,
            districts_found=18,
        )
        assert assessment.confidence_score == 0.78
        assert assessment.tier == ConfidenceTier.MEDIUM
