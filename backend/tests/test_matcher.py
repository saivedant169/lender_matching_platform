"""Tests for the matching engine against the seeded lender catalog."""
from __future__ import annotations

from app.engine import match_all
from app.models import Lender
from factories import make_context


def _lenders(db):
    return db.query(Lender).all()


def _by_name(db, **ctx):
    return {m.lender_name: m for m in match_all(make_context(**ctx), _lenders(db))}


def test_strong_borrower_eligible_at_multiple_lenders(seeded_db):
    eligible = {m.lender_name for m in match_all(make_context(), _lenders(seeded_db)) if m.eligible}
    assert {"Falcon Equipment Finance", "Stearns Bank", "Apex Commercial Capital"} <= eligible


def test_advantage_rejects_over_75k_cap(seeded_db):
    adv = _by_name(seeded_db, amount=80_000)["Advantage+ Financing"]
    assert not adv.eligible


def test_apex_best_program_is_the_top_tier(seeded_db):
    apex = _by_name(seeded_db)["Apex Commercial Capital"]
    assert apex.eligible and apex.best_program_name == "A+ Rate"


def test_scoring_bands_separate_eligible_from_ineligible(seeded_db):
    for m in match_all(make_context(), _lenders(seeded_db)):
        if m.eligible:
            assert m.fit_score >= 60
        else:
            assert m.fit_score <= 45


def test_results_sorted_by_fit_score_desc(seeded_db):
    scores = [m.fit_score for m in match_all(make_context(), _lenders(seeded_db))]
    assert scores == sorted(scores, reverse=True)


def test_ineligible_reason_is_specific(seeded_db):
    # A California borrower is excluded by Apex's restricted-states rule.
    apex = _by_name(seeded_db, state="CA")["Apex Commercial Capital"]
    assert not apex.eligible
    failed = " ".join(c.message for c in apex.criteria if not c.passed)
    assert "CA" in failed


def test_corp_only_routing_for_corporation_without_pg(seeded_db):
    # No FICO, strong PayNet + long TIB, corporation -> Stearns corporate-only path.
    ctx = dict(business_type="corporation", fico=None, paynet_score=705,
               years_in_business=11, transunion_score=None)
    stearns = _by_name(seeded_db, **ctx)["Stearns Bank"]
    assert stearns.eligible and "Corp-Only" in (stearns.best_program_name or "")


def test_llc_cannot_use_corp_only_path(seeded_db):
    # Same profile but an LLC fails the corporate-only business-type gate everywhere.
    ctx = dict(business_type="llc", fico=None, paynet_score=705,
               years_in_business=11, transunion_score=None)
    stearns = _by_name(seeded_db, **ctx)["Stearns Bank"]
    assert not stearns.eligible
