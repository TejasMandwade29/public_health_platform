"""
Data Quality & Confidence Scoring Framework — Maharashtra Public Health Observatory.

Assigns a confidence badge (HIGH / MEDIUM / LOW) to each record and to
entire datasets based on data completeness, normalization quality, and
validation results.

Confidence tiers:
  HIGH   (0.8 – 1.0): Complete record, exact district match, no validation issues.
  MEDIUM (0.5 – 0.79): Minor issues — some interpolation, alias-matched districts.
  LOW    (0.0 – 0.49): Major problems — fuzzy-matched district, heavy missing data.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum

from etl.normalizers import NormalizationResult
from etl.validators import ValidationIssue

logger = logging.getLogger("etl.quality")


class ConfidenceTier(str, Enum):
    """Confidence tiers for data quality badges."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class QualityAssessment:
    """
    Quality assessment result for a single record or dataset.

    Attributes:
        confidence_score: Numeric score from 0.0 to 1.0.
        tier: HIGH / MEDIUM / LOW classification.
        factors: List of reasons that influenced the score.
    """
    confidence_score: float
    tier: ConfidenceTier
    factors: list[str]


def classify_tier(score: float) -> ConfidenceTier:
    """Map a numeric 0.0–1.0 score to a tier."""
    if score >= 0.8:
        return ConfidenceTier.HIGH
    elif score >= 0.5:
        return ConfidenceTier.MEDIUM
    else:
        return ConfidenceTier.LOW


class QualityEngine:
    """
    Computes record-level and dataset-level confidence scores.

    Scoring methodology:

    A record starts at score=1.0 and penalties are subtracted for each
    quality issue detected:

      Issue                         | Penalty
      ------------------------------|--------
      Missing non-nullable field    | -0.15 per field
      District resolved via alias   | -0.05
      District resolved via fuzzy   | -0.30
      District unresolved           | -0.50
      Range violation               | -0.10 per violation
      Duplicate flag                | -0.20

    The final score is clamped to [0.0, 1.0].

    Dataset-level score is the mean of all record-level scores.
    """

    # Penalty constants
    PENALTY_MISSING_FIELD: float = 0.15
    PENALTY_ALIAS_MATCH: float = 0.05
    PENALTY_FUZZY_MATCH: float = 0.30
    PENALTY_UNRESOLVED: float = 0.50
    PENALTY_RANGE_VIOLATION: float = 0.10
    PENALTY_DUPLICATE: float = 0.20

    def score_record(
        self,
        missing_fields: int = 0,
        normalization_result: NormalizationResult | None = None,
        range_violations: int = 0,
        is_duplicate: bool = False,
    ) -> QualityAssessment:
        """
        Compute a confidence score for a single record.

        Args:
            missing_fields: Number of non-nullable fields that are NULL.
            normalization_result: Result from DistrictNormalizer, if available.
            range_violations: Number of out-of-range values in this record.
            is_duplicate: Whether this record is flagged as a duplicate.

        Returns:
            QualityAssessment with score, tier, and explanatory factors.
        """
        score = 1.0
        factors: list[str] = []

        # --- Missing fields ---
        if missing_fields > 0:
            penalty = missing_fields * self.PENALTY_MISSING_FIELD
            score -= penalty
            factors.append(f"{missing_fields} missing fields (-{penalty:.2f})")

        # --- District normalization ---
        if normalization_result is not None:
            if not normalization_result.matched:
                score -= self.PENALTY_UNRESOLVED
                factors.append(
                    f"District unresolved: '{normalization_result.original}' "
                    f"(-{self.PENALTY_UNRESOLVED:.2f})"
                )
            elif normalization_result.method in ("fuzzy_match", "fuzzy_match_warning"):
                score -= self.PENALTY_FUZZY_MATCH
                warning_suffix = " (Review Warning)" if normalization_result.method == "fuzzy_match_warning" else ""
                factors.append(
                    f"Fuzzy-matched{warning_suffix} district '{normalization_result.original}' "
                    f"→ '{normalization_result.canonical}' "
                    f"(-{self.PENALTY_FUZZY_MATCH:.2f})"
                )
            elif normalization_result.method == "alias_lookup":
                score -= self.PENALTY_ALIAS_MATCH
                factors.append(
                    f"Alias-matched district '{normalization_result.original}' "
                    f"→ '{normalization_result.canonical}' "
                    f"(-{self.PENALTY_ALIAS_MATCH:.2f})"
                )
            # exact_match: no penalty

        # --- Range violations ---
        if range_violations > 0:
            penalty = range_violations * self.PENALTY_RANGE_VIOLATION
            score -= penalty
            factors.append(f"{range_violations} range violations (-{penalty:.2f})")

        # --- Duplicate ---
        if is_duplicate:
            score -= self.PENALTY_DUPLICATE
            factors.append(f"Duplicate record (-{self.PENALTY_DUPLICATE:.2f})")

        # Clamp
        score = max(0.0, min(1.0, score))
        tier = classify_tier(score)

        if not factors:
            factors.append("Complete record, no issues")

        return QualityAssessment(
            confidence_score=round(score, 2),
            tier=tier,
            factors=factors,
        )

    def score_dataset(
        self,
        record_scores: list[float],
        validation_issues: list[ValidationIssue] | None = None,
        total_expected_districts: int = 36,
        districts_found: int = 0,
    ) -> QualityAssessment:
        """
        Compute an aggregate confidence score for an entire dataset.

        The dataset score is a weighted combination of:
          - Mean record score (70% weight)
          - District completeness ratio (30% weight)

        Additional factors from validation issues are appended.
        """
        factors: list[str] = []

        # Mean record score
        if record_scores:
            mean_score = sum(record_scores) / len(record_scores)
        else:
            mean_score = 0.0
            factors.append("No records processed")

        # District completeness
        if total_expected_districts > 0:
            district_completeness = districts_found / total_expected_districts
        else:
            district_completeness = 0.0

        factors.append(
            f"Mean record confidence: {mean_score:.2f}"
        )
        factors.append(
            f"District coverage: {districts_found}/{total_expected_districts} "
            f"({district_completeness * 100:.0f}%)"
        )

        composite = (0.7 * mean_score) + (0.3 * district_completeness)

        # Apply penalties for critical validation issues
        if validation_issues:
            error_count = sum(
                1 for v in validation_issues if v.severity == "error"
            )
            if error_count > 0:
                penalty = min(0.2, error_count * 0.05)
                composite -= penalty
                factors.append(
                    f"{error_count} validation errors (-{penalty:.2f})"
                )

        composite = max(0.0, min(1.0, composite))
        tier = classify_tier(composite)

        return QualityAssessment(
            confidence_score=round(composite, 2),
            tier=tier,
            factors=factors,
        )
