"""The underwriting workflow.

A run executes four discrete, individually-testable steps:

    1. validate   — application completeness
    2. derive     — build the feature-derived ApplicationContext
    3. match      — evaluate every lender, **in parallel**, each step **retried**
    4. persist    — write the run, results and per-criterion breakdown

Each step is a plain function; ``run_underwriting`` orchestrates them and owns run
status, timestamps, the summary, and error handling. The shape (discrete steps +
fan-out parallelism + per-step retries) maps directly onto a Hatchet workflow — see
DECISIONS.md for why this is implemented natively rather than on a Hatchet server.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from sqlalchemy.orm import Session, selectinload

from ..engine import LenderMatch, match_lender
from ..enums import ApplicationStatus, RunStatus
from ..models import (
    Application,
    CriterionResult,
    Lender,
    MatchResult,
    MatchRun,
    Program,
)
from ..rules import ApplicationContext
from .retry import with_retry


class ValidationError(Exception):
    """Raised when an application is too incomplete to underwrite."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


# -- Step 1: validate ---------------------------------------------------------


def validate_application(application: Application) -> list[str]:
    """Return a list of completeness problems (empty list == valid)."""
    problems: list[str] = []
    if application.business is None:
        problems.append("Business profile is missing.")
    else:
        if not application.business.industry:
            problems.append("Business industry is required.")
        if not application.business.state:
            problems.append("Business state is required.")
    if application.loan_request is None:
        problems.append("Loan request is missing.")
    else:
        if application.loan_request.amount <= 0:
            problems.append("Loan amount must be greater than zero.")
        if application.loan_request.term_months <= 0:
            problems.append("Loan term must be greater than zero.")
        if not application.loan_request.equipment_type:
            problems.append("Equipment type is required.")
    return problems


# -- Step 2: derive -----------------------------------------------------------


def derive_features(application: Application) -> ApplicationContext:
    return ApplicationContext.from_application(application)


# -- Step 3: match (parallel + retried) ---------------------------------------


def load_active_lenders(db: Session) -> list[Lender]:
    """Eager-load lenders with programs and rules so matching needs no further I/O
    (safe to run inside worker threads)."""
    return (
        db.query(Lender)
        .filter(Lender.active.is_(True))
        .options(
            selectinload(Lender.programs).selectinload(Program.rules),
            selectinload(Lender.rules),
        )
        .all()
    )


@with_retry(attempts=3)
async def _match_one(ctx: ApplicationContext, lender: Lender) -> LenderMatch:
    # Offload the (synchronous) evaluation to a worker thread so all lenders are
    # scored concurrently; the retry decorator guards against transient failures.
    return await asyncio.to_thread(match_lender, ctx, lender)


async def match_lenders(
    ctx: ApplicationContext, lenders: list[Lender]
) -> list[LenderMatch]:
    matches = list(await asyncio.gather(*(_match_one(ctx, ln) for ln in lenders)))
    matches.sort(key=lambda m: (m.eligible, m.fit_score), reverse=True)
    return matches


# -- Step 4: persist ----------------------------------------------------------


def persist_results(db: Session, run: MatchRun, matches: list[LenderMatch]) -> None:
    for match in matches:
        result = MatchResult(
            run_id=run.id,
            lender_id=match.lender_id,
            lender_name=match.lender_name,
            eligible=match.eligible,
            best_program_id=match.best_program_id,
            best_program_name=match.best_program_name,
            rate=match.rate,
            fit_score=match.fit_score,
            summary=match.summary,
        )
        db.add(result)
        db.flush()  # assign result.id
        for criterion in match.criteria:
            db.add(
                CriterionResult(
                    result_id=result.id,
                    program_id=match.shown_program_id,
                    program_name=match.shown_program_name,
                    rule_type=criterion.rule_type,
                    label=criterion.label,
                    passed=criterion.passed,
                    is_hard=criterion.is_hard,
                    required=criterion.required,
                    actual=criterion.actual,
                    message=criterion.message,
                )
            )
    db.commit()


# -- Orchestrator -------------------------------------------------------------


async def run_underwriting(db: Session, application_id: int) -> MatchRun:
    """Execute the full workflow for an application and return the persisted run."""
    application = db.get(Application, application_id)
    if application is None:
        raise ValueError(f"Application {application_id} not found")

    run = MatchRun(
        application_id=application.id,
        status=RunStatus.running.value,
        started_at=_now(),
    )
    db.add(run)
    application.status = ApplicationStatus.processing.value
    db.commit()
    db.refresh(run)

    try:
        problems = validate_application(application)
        if problems:
            run.status = RunStatus.failed.value
            run.error = " ".join(problems)
            run.completed_at = _now()
            application.status = ApplicationStatus.failed.value
            db.commit()
            db.refresh(run)
            return run

        ctx = derive_features(application)
        lenders = load_active_lenders(db)
        matches = await match_lenders(ctx, lenders)
        persist_results(db, run, matches)

        eligible = sum(1 for m in matches if m.eligible)
        run.status = RunStatus.completed.value
        run.completed_at = _now()
        run.summary = {
            "lenders_evaluated": len(matches),
            "eligible": eligible,
            "ineligible": len(matches) - eligible,
            "top_match": matches[0].lender_name if matches else None,
            "top_score": matches[0].fit_score if matches else None,
        }
        application.status = ApplicationStatus.completed.value
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:  # noqa: BLE001 - record failure on the run, then re-raise
        db.rollback()
        run = db.get(MatchRun, run.id)
        if run is not None:
            run.status = RunStatus.failed.value
            run.error = str(exc)
            run.completed_at = _now()
            db.commit()
            db.refresh(run)
        raise
