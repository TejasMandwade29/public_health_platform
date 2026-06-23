"""
District Name Normalizer — Maharashtra Public Health Observatory.

Implements a three-tier normalization strategy:

  Tier 1: Exact alias lookup (deterministic, confidence = 1.0)
  Tier 2: Cleaned string matching after whitespace/case normalization (confidence = 0.95)
  Tier 3: Fuzzy token-set matching via difflib (confidence = 0.5–0.9)

The canonical district list and alias mappings are sourced from
docs/data-dictionary.md Section 2.
"""

from __future__ import annotations

import difflib
import re
import logging
from dataclasses import dataclass

logger = logging.getLogger("etl.normalizers")


# ---------------------------------------------------------------------------
# Canonical 36-district list for Maharashtra
# ---------------------------------------------------------------------------
CANONICAL_DISTRICTS: list[str] = [
    "Ahilyanagar",
    "Akola",
    "Amravati",
    "Beed",
    "Bhandara",
    "Buldhana",
    "Chandrapur",
    "Chhatrapati Sambhajinagar",
    "Dharashiv",
    "Dhule",
    "Gadchiroli",
    "Gondia",
    "Hingoli",
    "Jalgaon",
    "Jalna",
    "Kolhapur",
    "Latur",
    "Mumbai City",
    "Mumbai Suburban",
    "Nagpur",
    "Nanded",
    "Nandurbar",
    "Nashik",
    "Palghar",
    "Parbhani",
    "Pune",
    "Raigad",
    "Ratnagiri",
    "Sangli",
    "Satara",
    "Sindhudurg",
    "Solapur",
    "Thane",
    "Wardha",
    "Washim",
    "Yavatmal",
]

# ---------------------------------------------------------------------------
# Alias map: historical/variant → canonical
# Keys must be lowercase for lookup.
# ---------------------------------------------------------------------------
DISTRICT_ALIASES: dict[str, str] = {
    # Official renames
    "ahmednagar": "Ahilyanagar",
    "ahmed nagar": "Ahilyanagar",
    "ahmadnagar": "Ahilyanagar",
    "aurangabad": "Chhatrapati Sambhajinagar",
    "chhatrapati sambhaji nagar": "Chhatrapati Sambhajinagar",
    "chatrapati sambhajinagar": "Chhatrapati Sambhajinagar",
    "osmanabad": "Dharashiv",
    "dharashiva": "Dharashiv",
    # Common misspellings
    "buldana": "Buldhana",
    "gondiya": "Gondia",
    "nasik": "Nashik",
    "bhir": "Beed",
    "bid": "Beed",
}

# Build a lowercase lookup set for canonical names
_CANONICAL_LOWER: dict[str, str] = {d.lower(): d for d in CANONICAL_DISTRICTS}


@dataclass
class NormalizationResult:
    """
    Result of a district name normalization attempt.

    Attributes:
        original: The raw input name before any processing.
        canonical: The resolved canonical district name, or None if unresolved.
        confidence: Confidence level of the match (0.0 to 1.0).
        method: Which normalization tier produced the match.
        matched: Whether the name was successfully resolved.
    """
    original: str
    canonical: str | None
    confidence: float
    method: str
    matched: bool


class DistrictNormalizer:
    """
    Normalizes raw district name strings to canonical Maharashtra district names.

    Usage:
        normalizer = DistrictNormalizer()
        result = normalizer.normalize("Aurangabad")
        # result.canonical == "Chhatrapati Sambhajinagar"
        # result.confidence == 1.0
        # result.method == "alias_lookup"

        result = normalizer.normalize("Aurngabad")
        # result.canonical == "Chhatrapati Sambhajinagar"
        # result.confidence == 0.85  (fuzzy)
        # result.method == "fuzzy_match"
    """

    def __init__(
        self,
        fuzzy_threshold: float = 0.75,
        extra_aliases: dict[str, str] | None = None,
    ) -> None:
        """
        Args:
            fuzzy_threshold: Minimum similarity ratio (0.0–1.0) for
                fuzzy matching to accept a candidate. Default 0.75.
            extra_aliases: Additional alias → canonical mappings to
                supplement the built-in table.
        """
        self.fuzzy_threshold = fuzzy_threshold

        # Merge built-in aliases with any extra ones
        self._aliases: dict[str, str] = dict(DISTRICT_ALIASES)
        if extra_aliases:
            for alias, canonical in extra_aliases.items():
                self._aliases[alias.strip().lower()] = canonical

    @staticmethod
    def _clean(name: str) -> str:
        """Normalize whitespace, case, and strip non-alpha noise."""
        name = name.strip().lower()
        # Collapse multiple spaces / tabs
        name = re.sub(r"\s+", " ", name)
        # Remove leading/trailing punctuation
        name = name.strip(".,;:-_'\"")
        return name

    def normalize(self, raw_name: str) -> NormalizationResult:
        """
        Attempt to resolve a raw district name string.

        The resolution proceeds through three tiers in order:
          1. Exact canonical match (case-insensitive)
          2. Alias table lookup
          3. Fuzzy string matching

        Returns:
            NormalizationResult with the match details.
        """
        if not raw_name or not raw_name.strip():
            return NormalizationResult(
                original=raw_name,
                canonical=None,
                confidence=0.0,
                method="empty_input",
                matched=False,
            )

        cleaned = self._clean(raw_name)

        # --- Tier 1: Exact canonical match ---
        if cleaned in _CANONICAL_LOWER:
            canonical = _CANONICAL_LOWER[cleaned]
            logger.debug(f"Tier 1 exact match: '{raw_name}' → '{canonical}'")
            return NormalizationResult(
                original=raw_name,
                canonical=canonical,
                confidence=1.0,
                method="exact_match",
                matched=True,
            )

        # --- Tier 2: Alias table lookup ---
        if cleaned in self._aliases:
            canonical = self._aliases[cleaned]
            logger.debug(f"Tier 2 alias match: '{raw_name}' → '{canonical}'")
            return NormalizationResult(
                original=raw_name,
                canonical=canonical,
                confidence=0.95,
                method="alias_lookup",
                matched=True,
            )

        # --- Tier 3: Fuzzy matching ---
        candidates = list(_CANONICAL_LOWER.keys()) + list(self._aliases.keys())
        matches = difflib.get_close_matches(
            cleaned, candidates, n=1, cutoff=self.fuzzy_threshold
        )
        if matches:
            best = matches[0]
            ratio = difflib.SequenceMatcher(None, cleaned, best).ratio()
            # Resolve the best match to its canonical name
            if best in _CANONICAL_LOWER:
                canonical = _CANONICAL_LOWER[best]
            else:
                canonical = self._aliases[best]

            confidence = round(ratio, 2)
            if ratio >= 0.90:
                logger.info(
                    f"Tier 3 fuzzy match (Auto Accept): '{raw_name}' → '{canonical}' "
                    f"(ratio={ratio:.2f})"
                )
                return NormalizationResult(
                    original=raw_name,
                    canonical=canonical,
                    confidence=confidence,
                    method="fuzzy_match",
                    matched=True,
                )
            elif ratio >= 0.75:
                logger.warning(
                    f"Tier 3 fuzzy match (Review Warning): '{raw_name}' → '{canonical}' "
                    f"(ratio={ratio:.2f})"
                )
                return NormalizationResult(
                    original=raw_name,
                    canonical=canonical,
                    confidence=confidence,
                    method="fuzzy_match_warning",
                    matched=True,
                )

        # --- Unresolved ---
        logger.warning(f"District name unresolved: '{raw_name}'")
        return NormalizationResult(
            original=raw_name,
            canonical=None,
            confidence=0.0,
            method="unresolved",
            matched=False,
        )

    def normalize_batch(
        self, names: list[str]
    ) -> list[NormalizationResult]:
        """Normalize a list of district names."""
        return [self.normalize(name) for name in names]
