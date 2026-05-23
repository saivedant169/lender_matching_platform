"""Unit tests for every rule evaluator — the critical matching logic."""
from __future__ import annotations

from app.rules import build_rule
from factories import make_context


def ev(rule_type, params, **ctx_overrides):
    return build_rule(rule_type, params).evaluate(make_context(**ctx_overrides))


# --- credit scores -----------------------------------------------------------


def test_min_fico_pass_has_positive_strength():
    r = ev("min_fico", {"min": 700}, fico=740)
    assert r.passed and r.strength > 0


def test_min_fico_fail_message_quotes_required_and_actual():
    r = ev("min_fico", {"min": 700}, fico=650)
    assert not r.passed
    assert "Minimum FICO is 700" in r.message and "650" in r.message


def test_min_fico_missing_score_fails():
    assert not ev("min_fico", {"min": 700}, fico=None).passed


def test_min_paynet_and_transunion():
    assert ev("min_paynet", {"min": 660}, paynet_score=700).passed
    assert not ev("min_paynet", {"min": 720}, paynet_score=700).passed
    assert ev("min_transunion", {"min": 700}, transunion_score=720).passed
    assert not ev("min_transunion", {"min": 700}, transunion_score=680).passed


# --- time in business / revenue ----------------------------------------------


def test_min_time_in_business():
    assert ev("min_time_in_business", {"min_years": 3}, years_in_business=6).passed
    assert not ev("min_time_in_business", {"min_years": 5}, years_in_business=2).passed


def test_min_annual_revenue_missing_fails():
    assert ev("min_annual_revenue", {"min": 500_000}, annual_revenue=900_000).passed
    assert not ev("min_annual_revenue", {"min": 3_000_000}, annual_revenue=900_000).passed
    assert not ev("min_annual_revenue", {"min": 500_000}, annual_revenue=None).passed


# --- loan amount -------------------------------------------------------------


def test_loan_amount_range_bounds():
    assert ev("loan_amount_range", {"min": 10_000, "max": 100_000}, amount=80_000).passed
    above = ev("loan_amount_range", {"min": 10_000, "max": 75_000}, amount=80_000)
    assert not above.passed and "exceeds" in above.message
    below = ev("loan_amount_range", {"min": 90_000}, amount=80_000)
    assert not below.passed and "below" in below.message


def test_industry_loan_cap_uses_override():
    # Manufacturing override raises the cap to 350k; construction uses the 250k default.
    cap = {"default_max": 250_000,
           "overrides": [{"keywords": ["Manufacturing", "Machine Tool"], "max": 350_000}]}
    assert ev("industry_loan_cap", cap, industry="Manufacturing", amount=300_000).passed
    assert not ev("industry_loan_cap", cap, industry="Construction", amount=300_000).passed


def test_max_term():
    assert ev("max_term_months", {"max": 60}, term_months=60).passed
    assert not ev("max_term_months", {"max": 48}, term_months=60).passed


def test_min_down_payment_pct():
    assert ev("min_down_payment_pct", {"min_pct": 10}, amount=80_000, down_payment=12_000).passed
    assert not ev("min_down_payment_pct", {"min_pct": 20}, amount=80_000, down_payment=12_000).passed


# --- equipment ---------------------------------------------------------------


def test_max_equipment_age():
    assert ev("max_equipment_age", {"max_years": 10}, equipment_year=2022, as_of_year=2025).passed
    assert not ev("max_equipment_age", {"max_years": 5}, equipment_year=2014, as_of_year=2025).passed


def test_max_equipment_age_unknown_is_not_applicable():
    r = ev("max_equipment_age", {"max_years": 5}, equipment_year=None)
    assert r.passed and r.applicable is False


def test_no_private_party():
    assert ev("no_private_party", {}, is_private_party=False).passed
    assert not ev("no_private_party", {}, is_private_party=True).passed


# --- geography / industry ----------------------------------------------------


def test_excluded_states():
    assert ev("excluded_states", {"states": ["CA", "NV"]}, state="TX").passed
    assert not ev("excluded_states", {"states": ["CA", "TX"]}, state="TX").passed


def test_excluded_industries_matches_industry_or_equipment():
    assert ev("excluded_industries", {"values": ["Cannabis"]}, industry="Construction").passed
    hit = ev("excluded_industries", {"values": ["Construction"]}, industry="Construction")
    assert not hit.passed and "Construction" in hit.message


def test_requires_industry():
    kw = {"keywords": ["Medical", "Dental"]}
    assert ev("requires_industry", kw, industry="Medical Practice").passed
    assert not ev("requires_industry", kw, industry="Construction").passed


def test_trucking_filter():
    assert ev("trucking_filter", {"mode": "exclude"}, industry="Construction").passed
    assert not ev("trucking_filter", {"mode": "exclude"}, industry="Long Haul Trucking").passed
    assert ev("trucking_filter", {"mode": "only"}, industry="Trucking", equipment_type="Class 8 Truck").passed
    assert not ev("trucking_filter", {"mode": "only"}, industry="Construction").passed


# --- borrower attributes -----------------------------------------------------


def test_requires_flags():
    assert not ev("requires_us_citizen", {}, is_us_citizen=False).passed
    assert not ev("requires_homeowner", {}, is_homeowner=False).passed
    assert not ev("requires_physical_location", {}, has_physical_location=False).passed
    assert ev("requires_us_citizen", {}, is_us_citizen=True).passed


def test_requires_business_type():
    assert ev("requires_business_type", {"types": ["corporation"]}, business_type="corporation").passed
    assert not ev("requires_business_type", {"types": ["corporation"]}, business_type="llc").passed


# --- credit history ----------------------------------------------------------


def test_bankruptcy_policy():
    assert ev("bankruptcy", {"allowed": True, "min_years_since_discharge": 5}, has_bankruptcy=False).passed
    assert not ev("bankruptcy", {"allowed": False}, has_bankruptcy=True).passed
    assert ev("bankruptcy", {"allowed": True, "min_years_since_discharge": 5},
              has_bankruptcy=True, bankruptcy_discharge_years=7).passed
    assert not ev("bankruptcy", {"allowed": True, "min_years_since_discharge": 5},
                  has_bankruptcy=True, bankruptcy_discharge_years=3).passed


def test_no_derogatory():
    flags = {"flags": ["judgments", "tax_liens", "repossessions"]}
    assert ev("no_derogatory", flags).passed
    tripped = ev("no_derogatory", flags, has_tax_liens=True)
    assert not tripped.passed and "tax liens" in tripped.message


# --- comparable credit (soft) ------------------------------------------------


def test_comparable_credit_present_and_missing():
    assert ev("comparable_credit", {"min_pct": 70}, amount=80_000, comparable_credit_amount=60_000).passed
    assert not ev("comparable_credit", {"min_pct": 70}, amount=80_000, comparable_credit_amount=40_000).passed
    missing = ev("comparable_credit", {"min_pct": 70}, amount=80_000, comparable_credit_amount=None)
    assert missing.applicable is False
