"""The matching engine.

For each lender it evaluates the application against every active program, where a
program's effective rule set is ``lender-wide rules + program rules``. A program is
eligible iff all of its **hard** criteria pass. A lender is eligible iff at least one
program is. The engine reports:

* eligibility (yes/no),
* the best-fitting program/tier when eligible,
* the specific failing criteria when ineligible (taken from the *closest* program),
* a fit score (0-100) for ranking.

The engine is ORM-friendly but only reads duck-typed attributes, so unit tests can
pass lightweight stand-ins instead of database rows.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from ..rules.base import CriterionResult, build_rule
from ..rules.context import ApplicationContext
from . import scoring


@dataclass
class ProgramEvaluation:
    program_id: Optional[int]
    program_name: str
    tier_rank: int
    sort_order: int
    rate: Optional[str]
    eligible: bool
    fit_score: float
    criteria: list[CriterionResult] = field(default_factory=list)

    @property
    def hard_failures(self) -> list[CriterionResult]:
        return [c for c in self.criteria if c.is_hard and not c.passed]


@dataclass
class LenderMatch:
    lender_id: Optional[int]
    lender_name: str
    eligible: bool
    fit_score: float
    summary: str
    # Program the criteria below were evaluated against (best tier, or closest miss).
    shown_program_id: Optional[int]
    shown_program_name: Optional[str]
    # Populated only when eligible.
    best_program_id: Optional[int] = None
    best_program_name: Optional[str] = None
    rate: Optional[str] = None
    criteria: list[CriterionResult] = field(default_factory=list)


def _evaluate_rule(row: Any, ctx: ApplicationContext) -> CriterionResult:
    """Build and run a single rule row, degrading gracefully on misconfiguration."""
    try:
        rule = build_rule(
            row.rule_type,
            row.params or {},
            label=row.label,
            message_template=row.message_template,
            weight=row.weight if row.weight is not None else 1.0,
            hard=bool(row.hard),
        )
        return rule.evaluate(ctx)
    except Exception as exc:  # noqa: BLE001 - surface config errors without crashing a run
        return CriterionResult(
            rule_type=getattr(row, "rule_type", "unknown"),
            label=getattr(row, "label", None) or getattr(row, "rule_type", "rule"),
            passed=False,
            is_hard=False,  # never let a misconfigured rule silently gate a lender
            message=f"Rule could not be evaluated: {exc}",
            strength=0.0,
        )


def evaluate_program(
    ctx: ApplicationContext, lender_rules: list[Any], program: Any
) -> ProgramEvaluation:
    rows = [r for r in lender_rules if r.active] + [
        r for r in program.rules if r.active
    ]
    criteria = [_evaluate_rule(r, ctx) for r in rows]
    eligible = all(c.passed for c in criteria if c.is_hard)
    score = (
        scoring.eligible_score(criteria, program)
        if eligible
        else scoring.ineligible_score(criteria)
    )
    return ProgramEvaluation(
        program_id=getattr(program, "id", None),
        program_name=program.name,
        tier_rank=getattr(program, "tier_rank", 1),
        sort_order=getattr(program, "sort_order", 0),
        rate=getattr(program, "rate", None),
        eligible=eligible,
        fit_score=score,
        criteria=criteria,
    )


def match_lender(ctx: ApplicationContext, lender: Any) -> LenderMatch:
    programs = [p for p in lender.programs if p.active]
    # Lender-wide rules are those not scoped to a specific program (program_id is null).
    lender_wide = [r for r in lender.rules if getattr(r, "program_id", None) is None]
    evaluations = [evaluate_program(ctx, lender_wide, p) for p in programs]
    eligible = [e for e in evaluations if e.eligible]

    if eligible:
        # Best eligible program = the lender's most-preferred terms the borrower
        # qualifies for: lowest sort_order (best rate/tier first), then strongest
        # tier rank, then highest fit score as a final tie-break.
        best = min(eligible, key=lambda e: (e.sort_order, e.tier_rank, -e.fit_score))
        return LenderMatch(
            lender_id=getattr(lender, "id", None),
            lender_name=lender.name,
            eligible=True,
            fit_score=best.fit_score,
            summary=f"Eligible · {best.program_name}"
            + (f" @ {best.rate}" if best.rate else ""),
            shown_program_id=best.program_id,
            shown_program_name=best.program_name,
            best_program_id=best.program_id,
            best_program_name=best.program_name,
            rate=best.rate,
            criteria=best.criteria,
        )

    if not evaluations:
        return LenderMatch(
            lender_id=getattr(lender, "id", None),
            lender_name=lender.name,
            eligible=False,
            fit_score=0.0,
            summary="No active programs configured",
            shown_program_id=None,
            shown_program_name=None,
            criteria=[],
        )

    # Closest miss: fewest hard failures, then most-preferred program, then score.
    closest = min(
        evaluations, key=lambda e: (len(e.hard_failures), e.sort_order, -e.fit_score)
    )
    n_failed = len(closest.hard_failures)
    noun = "criterion" if n_failed == 1 else "criteria"
    return LenderMatch(
        lender_id=getattr(lender, "id", None),
        lender_name=lender.name,
        eligible=False,
        fit_score=closest.fit_score,
        summary=f"{n_failed} {noun} not met · closest: {closest.program_name}",
        shown_program_id=closest.program_id,
        shown_program_name=closest.program_name,
        criteria=closest.criteria,
    )


def match_all(ctx: ApplicationContext, lenders: list[Any]) -> list[LenderMatch]:
    """Evaluate every active lender and return matches ranked by fit score."""
    matches = [match_lender(ctx, ln) for ln in lenders if getattr(ln, "active", True)]
    matches.sort(key=lambda m: (m.eligible, m.fit_score), reverse=True)
    return matches
