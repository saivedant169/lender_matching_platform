"""Fit-score computation (0-100).

Design goals
------------
1. An **eligible** lender always outranks an **ineligible** one. We enforce this with
   disjoint bands: eligible scores live in [ELIGIBLE_FLOOR, 100], ineligible scores in
   [0, INELIGIBLE_CAP], and INELIGIBLE_CAP < ELIGIBLE_FLOOR.
2. Among eligible programs, scores reflect *how comfortably* criteria were met (the
   weighted average of per-criterion ``strength``), nudged by tier strength.
3. Among ineligible lenders, "near misses" rank above hard rejections — the score is
   proportional to the share of hard requirements that passed.

The constants are intentionally simple and documented; tune them in one place.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from ..rules.base import CriterionResult

ELIGIBLE_FLOOR = 60.0
ELIGIBLE_SPAN = 40.0  # eligible scores span 60..100
INELIGIBLE_CAP = 45.0  # ineligible scores span 0..45
# Each tier below the top trims the strength average slightly (Tier 1 > Tier 2 > ...).
TIER_PENALTY = 0.03


class _ProgramLike(Protocol):
    tier_rank: int


def _weighted_strength(results: Sequence[CriterionResult]) -> float:
    applicable = [r for r in results if r.applicable]
    if not applicable:
        return 1.0
    total_weight = sum(r.weight for r in applicable) or 1.0
    return sum(r.strength * r.weight for r in applicable) / total_weight


def eligible_score(results: Sequence[CriterionResult], program: _ProgramLike) -> float:
    """Score for a program the application *qualifies* for (>= ELIGIBLE_FLOOR)."""
    base = _weighted_strength(results)
    tier_factor = max(0.0, 1.0 - TIER_PENALTY * (max(program.tier_rank, 1) - 1))
    score = ELIGIBLE_FLOOR + ELIGIBLE_SPAN * base * tier_factor
    return round(min(100.0, score), 1)


def ineligible_score(results: Sequence[CriterionResult]) -> float:
    """Score for a program the application fails (<= INELIGIBLE_CAP)."""
    hard = [r for r in results if r.is_hard]
    if not hard:
        return 0.0
    passed = sum(1 for r in hard if r.passed)
    return round(INELIGIBLE_CAP * passed / len(hard), 1)
