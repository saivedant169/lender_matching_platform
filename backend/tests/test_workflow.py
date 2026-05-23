"""Tests for the underwriting workflow: validation, orchestration, retries."""
from __future__ import annotations

import asyncio

import pytest

from app import crud
from app.models import Application, Business, MatchResult
from app.schemas.application import ApplicationCreate
from app.workflow import run_underwriting, validate_application, with_retry
from factories import make_application_payload


def test_validate_flags_missing_components():
    problems = validate_application(Application())
    assert any("Business" in p for p in problems)
    assert any("Loan request" in p for p in problems)


def test_run_underwriting_completes_and_persists(seeded_db):
    app = crud.create_application(seeded_db, ApplicationCreate(**make_application_payload()))
    run = asyncio.run(run_underwriting(seeded_db, app.id))
    assert run.status == "completed"
    assert run.summary["lenders_evaluated"] == 5
    assert run.summary["eligible"] >= 1
    assert seeded_db.query(MatchResult).filter_by(run_id=run.id).count() == 5


def test_run_underwriting_marks_incomplete_as_failed(seeded_db):
    app = Application(
        business=Business(
            legal_name="No Loan Co", industry="Construction", state="TX", years_in_business=5
        )
    )
    seeded_db.add(app)
    seeded_db.commit()
    run = asyncio.run(run_underwriting(seeded_db, app.id))
    assert run.status == "failed" and run.error


def test_retry_succeeds_after_transient_failures():
    calls = {"n": 0}

    @with_retry(attempts=3, base_delay=0)
    async def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ValueError("transient")
        return "ok"

    assert asyncio.run(flaky()) == "ok"
    assert calls["n"] == 3


def test_retry_reraises_after_exhausting_attempts():
    @with_retry(attempts=2, base_delay=0)
    async def always_fails():
        raise ValueError("boom")

    with pytest.raises(ValueError):
        asyncio.run(always_fails())
