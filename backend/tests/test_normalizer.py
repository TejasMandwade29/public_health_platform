"""
Unit tests for the District Normalizer.
"""

import sys
from pathlib import Path

# Ensure the backend directory is on the Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from etl.normalizers import (
    DistrictNormalizer,
    CANONICAL_DISTRICTS,
    NormalizationResult,
)


class TestDistrictNormalizer:
    """Test suite for the three-tier district normalization strategy."""

    def setup_method(self) -> None:
        self.normalizer = DistrictNormalizer()

    # --- Tier 1: Exact match ---

    def test_exact_match_canonical_name(self) -> None:
        result = self.normalizer.normalize("Pune")
        assert result.matched is True
        assert result.canonical == "Pune"
        assert result.confidence == 1.0
        assert result.method == "exact_match"

    def test_exact_match_case_insensitive(self) -> None:
        result = self.normalizer.normalize("NAGPUR")
        assert result.matched is True
        assert result.canonical == "Nagpur"
        assert result.confidence == 1.0

    def test_exact_match_with_whitespace(self) -> None:
        result = self.normalizer.normalize("  Mumbai City  ")
        assert result.matched is True
        assert result.canonical == "Mumbai City"

    # --- Tier 2: Alias lookup ---

    def test_alias_ahmednagar_to_ahilyanagar(self) -> None:
        result = self.normalizer.normalize("Ahmednagar")
        assert result.matched is True
        assert result.canonical == "Ahilyanagar"
        assert result.confidence == 0.95
        assert result.method == "alias_lookup"

    def test_alias_aurangabad_to_sambhajinagar(self) -> None:
        result = self.normalizer.normalize("Aurangabad")
        assert result.matched is True
        assert result.canonical == "Chhatrapati Sambhajinagar"

    def test_alias_osmanabad_to_dharashiv(self) -> None:
        result = self.normalizer.normalize("Osmanabad")
        assert result.matched is True
        assert result.canonical == "Dharashiv"

    def test_alias_nasik_to_nashik(self) -> None:
        result = self.normalizer.normalize("Nasik")
        assert result.matched is True
        assert result.canonical == "Nashik"

    def test_alias_buldana_to_buldhana(self) -> None:
        result = self.normalizer.normalize("Buldana")
        assert result.matched is True
        assert result.canonical == "Buldhana"

    # --- Tier 3: Fuzzy matching ---

    def test_fuzzy_match_minor_typo(self) -> None:
        result = self.normalizer.normalize("Kolhpur")
        # Should fuzzy-match to "Kolhapur" and auto-accept
        assert result.matched is True
        assert result.canonical == "Kolhapur"
        assert result.method == "fuzzy_match"
        assert result.confidence >= 0.90

    def test_fuzzy_match_warning_typo(self) -> None:
        result = self.normalizer.normalize("Kolhupur")
        # Should fuzzy-match to "Kolhapur" and trigger warning
        assert result.matched is True
        assert result.canonical == "Kolhapur"
        assert result.method == "fuzzy_match_warning"
        assert 0.75 <= result.confidence < 0.90


    # --- Failure cases ---

    def test_empty_input(self) -> None:
        result = self.normalizer.normalize("")
        assert result.matched is False
        assert result.canonical is None

    def test_completely_unknown_name(self) -> None:
        result = self.normalizer.normalize("XyzNotADistrict123")
        assert result.matched is False
        assert result.canonical is None
        assert result.method == "unresolved"

    # --- Batch processing ---

    def test_batch_normalization(self) -> None:
        names = ["Pune", "Aurangabad", "Nasik", "UnknownPlace"]
        results = self.normalizer.normalize_batch(names)
        assert len(results) == 4
        assert results[0].canonical == "Pune"
        assert results[1].canonical == "Chhatrapati Sambhajinagar"
        assert results[2].canonical == "Nashik"
        assert results[3].matched is False

    # --- Canonical list integrity ---

    def test_canonical_list_has_36_districts(self) -> None:
        assert len(CANONICAL_DISTRICTS) == 36

    def test_all_canonical_names_resolve_to_themselves(self) -> None:
        for district in CANONICAL_DISTRICTS:
            result = self.normalizer.normalize(district)
            assert result.matched is True
            assert result.canonical == district
            assert result.confidence == 1.0
