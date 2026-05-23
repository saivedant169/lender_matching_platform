"""Normalized seed data for the five provided lender guideline documents.

This module is the single source of truth that turns five PDFs into structured
policy. Each lender is a plain dict of {lender metadata, lender-wide rules, programs},
and each program is {metadata, rules}. A rule is {rule_type, params, ...flags}.

Onboarding a new lender = append one dict here (or POST the same shape to the API).
No engine, schema, or matcher changes are required. Where a guideline could not be
represented with the current rule types, it is noted inline and in DECISIONS.md.
"""
from __future__ import annotations

from typing import Any

# Convenience: a hard rule is the default; pass hard=False for scoring-only (soft) rules.


def _rule(rule_type: str, params: dict[str, Any] | None = None, **meta: Any) -> dict[str, Any]:
    rule: dict[str, Any] = {"rule_type": rule_type, "params": params or {}}
    rule.update(meta)
    return rule


# ---------------------------------------------------------------------------
# 1. Stearns Bank — Equipment Finance Credit Box
#    Three policy families (with PayNet / no PayNet / corp-only), three tiers each.
# ---------------------------------------------------------------------------
STEARNS = {
    "name": "Stearns Bank",
    "slug": "stearns-bank",
    "source_document": "stearns-bank-ef-credit-box.pdf",
    "description": "Equipment Finance Credit Box. Tiered by FICO, PayNet and time in "
    "business, with separate paths for no-PayNet and corporate-only credit.",
    "contact": {"note": "Member FDIC. Guidelines subject to lender discretion."},
    "rules": [
        _rule(
            "excluded_industries",
            {
                "values": [
                    "Gaming", "Gambling", "Hazmat", "Oil & Gas", "MSB",
                    "Adult Entertainment", "Weapons", "Firearms", "Tanning Salon",
                    "Beauty Salon", "Tattoo", "Piercing", "Aesthetic", "Real Estate",
                    "OTR", "Restaurant", "Car Wash", "Non-Essential Use",
                ]
            },
            label="Restricted industries",
        ),
        _rule("requires_physical_location", label="Physical location required"),
        _rule(
            "bankruptcy",
            {"allowed": True, "min_years_since_discharge": 7},
            label="No bankruptcy in last 7 years",
        ),
        # "Single open/closed account >= requested amount" -> approximated as 100%
        # comparable installment credit (soft; manual underwriting confirms specifics).
        _rule("comparable_credit", {"min_pct": 100}, label="Comparable open account", hard=False),
    ],
    "programs": [
        # Family A — standard, PayNet available.
        {"name": "Standard · Tier 1", "family": "Standard (PayNet)", "tier_rank": 1, "sort_order": 10,
         "rules": [_rule("min_fico", {"min": 725}), _rule("min_time_in_business", {"min_years": 3}),
                   _rule("min_paynet", {"min": 685})]},
        {"name": "Standard · Tier 2", "family": "Standard (PayNet)", "tier_rank": 2, "sort_order": 11,
         "rules": [_rule("min_fico", {"min": 710}), _rule("min_time_in_business", {"min_years": 3}),
                   _rule("min_paynet", {"min": 675})]},
        {"name": "Standard · Tier 3", "family": "Standard (PayNet)", "tier_rank": 3, "sort_order": 12,
         "rules": [_rule("min_fico", {"min": 700}), _rule("min_time_in_business", {"min_years": 2}),
                   _rule("min_paynet", {"min": 665})]},
        # Family B — no PayNet on file (FICO + TIB only).
        {"name": "No-PayNet · Tier 1", "family": "No PayNet", "tier_rank": 1, "sort_order": 20,
         "rules": [_rule("min_fico", {"min": 735}), _rule("min_time_in_business", {"min_years": 5})]},
        {"name": "No-PayNet · Tier 2", "family": "No PayNet", "tier_rank": 2, "sort_order": 21,
         "rules": [_rule("min_fico", {"min": 720}), _rule("min_time_in_business", {"min_years": 3})]},
        {"name": "No-PayNet · Tier 3", "family": "No PayNet", "tier_rank": 3, "sort_order": 22,
         "rules": [_rule("min_fico", {"min": 710}), _rule("min_time_in_business", {"min_years": 2})]},
        # Family C — corporate-only (business credit; PayNet + TIB, no PG FICO).
        {"name": "Corp-Only · Tier 1", "family": "Corp Only", "tier_rank": 1, "sort_order": 30,
         "rules": [_rule("requires_business_type", {"types": ["corporation"]}),
                   _rule("min_paynet", {"min": 700}), _rule("min_time_in_business", {"min_years": 10})]},
        {"name": "Corp-Only · Tier 2", "family": "Corp Only", "tier_rank": 2, "sort_order": 31,
         "rules": [_rule("requires_business_type", {"types": ["corporation"]}),
                   _rule("min_paynet", {"min": 690}), _rule("min_time_in_business", {"min_years": 5})]},
        {"name": "Corp-Only · Tier 3", "family": "Corp Only", "tier_rank": 3, "sort_order": 32,
         "rules": [_rule("requires_business_type", {"types": ["corporation"]}),
                   _rule("min_paynet", {"min": 680}), _rule("min_time_in_business", {"min_years": 5})]},
    ],
}


# ---------------------------------------------------------------------------
# 2. Apex Commercial Capital — Broker Guidelines
#    A+/A/B/C standard pricing, Medical pricing, and Corp-only buy rate.
# ---------------------------------------------------------------------------
_APEX_EQUIPMENT_KEYWORDS = [
    "Arbor", "Landscaping", "Automotive Repair", "Construction", "Trade Contractor",
    "Cleaning", "Forklift", "Industrial Machinery", "Machine Tools",
    "Medical", "Dental", "Veterinarian", "Waste Management",
]
APEX = {
    "name": "Apex Commercial Capital",
    "slug": "apex-commercial",
    "source_document": "apex-commercial-broker-guidelines.pdf",
    "description": "Equipment finance broker program. Tiered A+/A/B/C pricing with "
    "personal guarantee, plus medical-practice and corporate-only paths.",
    "contact": {"submissions": "credit@apexcommercial.com", "effective": "2025-08-21"},
    "rules": [
        _rule("excluded_states", {"states": ["CA", "NV", "ND", "VT"]}, label="Restricted states"),
        _rule(
            "excluded_industries",
            {
                "values": [
                    "Aircraft", "Boat", "ATM", "Audio/Visual", "Cannabis", "Casino",
                    "Gambling", "Church", "Non-profit", "Copier", "Electric Vehicle",
                    "Fad Medical", "Furniture", "Kiosk", "Leasehold Improvement",
                    "Logging", "Nail Salon", "Petroleum", "Oil", "Gas", "Signage",
                    "Tanning Bed", "Trucking", "Long Haul",
                ]
            },
            label="Excluded industries/equipment",
        ),
        _rule("max_equipment_age", {"max_years": 15}, label="Equipment age (max 15 yrs)"),
        _rule("no_private_party", label="No private-party sales"),
        _rule("loan_amount_range", {"min": 10000}, label="Minimum deal size"),
    ],
    "programs": [
        {"name": "A+ Rate", "family": "Standard", "tier_rank": 1, "rate": "6.50%–6.75%", "sort_order": 1,
         "description": "App-only up to $200K. Max collateral age 5 yrs.",
         "rules": [_rule("min_fico", {"min": 720}), _rule("min_paynet", {"min": 670}),
                   _rule("min_time_in_business", {"min_years": 5}),
                   _rule("max_equipment_age", {"max_years": 5}),
                   _rule("loan_amount_range", {"min": 10000, "max": 500000})]},
        {"name": "A Rate", "family": "Standard", "tier_rank": 2, "rate": "7.00%–7.75%", "sort_order": 2,
         "description": "App-only up to $200K.",
         "rules": [_rule("min_fico", {"min": 700}), _rule("min_paynet", {"min": 660}),
                   _rule("min_time_in_business", {"min_years": 5}),
                   _rule("loan_amount_range", {"min": 10000, "max": 500000})]},
        {"name": "B Rate", "family": "Standard", "tier_rank": 3, "rate": "7.50%–8.75%", "sort_order": 3,
         "description": "App-only up to $100K.",
         "rules": [_rule("min_fico", {"min": 670}), _rule("min_paynet", {"min": 650}),
                   _rule("min_time_in_business", {"min_years": 3}),
                   _rule("loan_amount_range", {"min": 10000, "max": 250000})]},
        {"name": "C Rate", "family": "Standard", "tier_rank": 4, "rate": "11.00%–12.00%", "sort_order": 4,
         "rules": [_rule("min_fico", {"min": 640}), _rule("min_paynet", {"min": 640}),
                   _rule("min_time_in_business", {"min_years": 2}),
                   _rule("loan_amount_range", {"min": 10000, "max": 100000})]},
        {"name": "Medical · A", "family": "Medical", "tier_rank": 1, "rate": "7.00%–7.25%", "sort_order": 5,
         "description": "Licensed practice (MD/DO/DMD/DDS/OD/DPM/DVM). App-only up to $200K.",
         "rules": [_rule("requires_industry", {"keywords": ["Medical", "Dental", "Veterinarian", "Doctor", "Physician", "DDS", "DMD"]}),
                   _rule("min_fico", {"min": 700}), _rule("min_time_in_business", {"min_years": 5}),
                   _rule("loan_amount_range", {"min": 10000, "max": 500000})]},
        {"name": "Medical · B", "family": "Medical", "tier_rank": 2, "rate": "7.50%–8.00%", "sort_order": 6,
         "rules": [_rule("requires_industry", {"keywords": ["Medical", "Dental", "Veterinarian", "Doctor", "Physician", "DDS", "DMD"]}),
                   _rule("min_fico", {"min": 670}), _rule("min_time_in_business", {"min_years": 2}),
                   _rule("loan_amount_range", {"min": 10000, "max": 250000})]},
        {"name": "Corp Only", "family": "Corp Only", "tier_rank": 1, "rate": "7.00% buy rate", "sort_order": 7,
         "description": "No PG. Requires $3MM+ sales, financials and comparable business credit.",
         "rules": [_rule("requires_business_type", {"types": ["corporation"]}),
                   _rule("min_time_in_business", {"min_years": 5}),
                   _rule("min_annual_revenue", {"min": 3000000}),
                   _rule("comparable_credit", {"min_pct": 75}, hard=False),
                   _rule("loan_amount_range", {"min": 10000, "max": 500000})]},
    ],
}


# ---------------------------------------------------------------------------
# 3. Advantage+ Financing — Broker ICP (non-trucking, up to $75K)
# ---------------------------------------------------------------------------
ADVANTAGE = {
    "name": "Advantage+ Financing",
    "slug": "advantage-plus",
    "source_document": "advantage-plus-broker-icp.pdf",
    "description": "Broker ideal customer profile for non-trucking applications up to "
    "$75K. Startups considered with stronger credit and a security deposit.",
    "contact": {"submissions": "SalesSupport@advantageplusfinancing.com", "phone": "(262) 439-7600"},
    "rules": [
        _rule("trucking_filter", {"mode": "exclude"}, label="Non-trucking only"),
        _rule("requires_us_citizen", label="US citizen required"),
        _rule("bankruptcy", {"allowed": False}, label="No bankruptcies"),
        _rule(
            "no_derogatory",
            {"flags": ["judgments", "foreclosures", "repossessions", "tax_liens", "recent_collections"]},
            label="No derogatory credit",
        ),
        _rule("min_down_payment_pct", {"min_pct": 10}, label="Minimum 10% down"),
        _rule("max_term_months", {"max": 60}, label="Max term 60 months"),
        _rule("loan_amount_range", {"min": 10000, "max": 75000}, label="$10K–$75K"),
        _rule("comparable_credit", {"min_pct": 80}, label="80% comparable credit", hard=False),
    ],
    "programs": [
        {"name": "Standard ICP", "family": "ICP", "tier_rank": 1, "rate": "A to B-", "sort_order": 1,
         "description": "Established businesses, 3+ yrs industry experience.",
         "rules": [_rule("min_fico", {"min": 680}), _rule("min_time_in_business", {"min_years": 3})]},
        {"name": "Start-Up", "family": "ICP", "tier_rank": 2, "rate": "A to B-", "sort_order": 2,
         "description": "Startups: higher FICO and an additional 10% security deposit (20% total).",
         "rules": [_rule("min_fico", {"min": 700}), _rule("min_down_payment_pct", {"min_pct": 20})]},
    ],
}


# ---------------------------------------------------------------------------
# 4. Citizens Bank — 2025 Equipment Finance Program (TransUnion-based, tiered)
# ---------------------------------------------------------------------------
CITIZENS = {
    "name": "Citizens Bank",
    "slug": "citizens-bank",
    "source_document": "citizens-bank-2025-ef-program.pdf",
    "description": "2025 Equipment Finance Program. TransUnion-scored, tiered by total "
    "relationship size, with homeownership and relationship requirements.",
    "contact": {"officer": "Joey Walter", "phone": "501-451-5113", "email": "joey.walter@thecitizensbank.net"},
    "rules": [
        _rule("excluded_states", {"states": ["CA"]}, label="No California"),
        _rule("excluded_industries", {"values": ["Cannabis"]}, label="No cannabis"),
        _rule("requires_us_citizen", label="US citizen required"),
        _rule("bankruptcy", {"allowed": True, "min_years_since_discharge": 5}, label="BK 5+ yrs discharged"),
        _rule("min_transunion", {"min": 700}, label="TransUnion 700+"),
    ],
    "programs": [
        {"name": "Tier 1 · General", "family": "Tiers", "tier_rank": 1, "rate": "Up to $75K all-in", "sort_order": 1,
         "description": "Total relationship up to $75K. Homeownership required.",
         "rules": [_rule("loan_amount_range", {"max": 75000}),
                   _rule("requires_homeowner"),
                   _rule("min_time_in_business", {"min_years": 2})]},
        {"name": "Tier 2 · Start-up / Non-Homeowner", "family": "Tiers", "tier_rank": 2, "rate": "Up to $50K all-in", "sort_order": 2,
         "description": "Total relationship up to $50K. Startups and non-homeowners.",
         "rules": [_rule("loan_amount_range", {"max": 50000})]},
        {"name": "Tier 3 · Full Financials", "family": "Tiers", "tier_rank": 3, "rate": "$75K–$1MM", "sort_order": 3,
         "description": "$75K–$1MM or deals outside Tiers 1–2; full financials required.",
         "rules": [_rule("loan_amount_range", {"min": 75000, "max": 1000000})]},
    ],
}


# ---------------------------------------------------------------------------
# 5. Falcon Equipment Finance — Rates & Programs
#    Non-trucking standard path + stricter trucking path; industry loan caps.
# ---------------------------------------------------------------------------
FALCON = {
    "name": "Falcon Equipment Finance",
    "slug": "falcon-ef",
    "source_document": "falcon-ef-rates-programs.pdf",
    "description": "Equipment finance with A–E rate grid. Loan caps vary by industry; "
    "trucking has stricter credit and equipment-age requirements.",
    "contact": {"officer": "Emma Tickner", "phone": "651.332.6517", "email": "ETickner@FalconEquipmentFinance.com"},
    "rules": [
        _rule("bankruptcy", {"allowed": True, "min_years_since_discharge": 15}, label="BK 15+ yrs discharged"),
        _rule("comparable_credit", {"min_pct": 70}, label="70% comparable credit", hard=False),
        _rule("loan_amount_range", {"min": 15000}, label="Minimum $15K financed"),
    ],
    "programs": [
        {"name": "Standard", "family": "Standard", "tier_rank": 1, "rate": "7.75%–13.75% (A–E)", "sort_order": 1,
         "description": "Non-trucking commercial. Manufacturing up to $350K, otherwise $250K.",
         "rules": [_rule("trucking_filter", {"mode": "exclude"}),
                   _rule("min_fico", {"min": 680}), _rule("min_paynet", {"min": 660}),
                   _rule("min_time_in_business", {"min_years": 3}),
                   _rule("industry_loan_cap",
                         {"default_max": 250000,
                          "overrides": [{"keywords": ["Manufacturing", "Machine Tool", "Woodworking"], "max": 350000}]})]},
        {"name": "Trucking", "family": "Trucking", "tier_rank": 1, "rate": "7.75%–13.75% (A–E)", "sort_order": 2,
         "description": "Trucking/transportation. A/B credits, Class 8 ≤10 yrs; up to $150K.",
         "rules": [_rule("trucking_filter", {"mode": "only"}),
                   _rule("min_fico", {"min": 700}), _rule("min_paynet", {"min": 680}),
                   _rule("min_time_in_business", {"min_years": 5}),
                   _rule("max_equipment_age", {"max_years": 10}),
                   _rule("industry_loan_cap", {"default_max": 150000})]},
    ],
}


LENDERS: list[dict[str, Any]] = [STEARNS, APEX, ADVANTAGE, CITIZENS, FALCON]
