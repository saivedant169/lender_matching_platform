"""Test data factories: a strong-borrower baseline that tests override per case."""
from __future__ import annotations

from typing import Any

from app.rules import ApplicationContext


def make_context(**overrides: Any) -> ApplicationContext:
    """A clean, strong applicant by default; pass overrides to weaken specific fields."""
    base: dict[str, Any] = dict(
        industry="Construction",
        state="TX",
        years_in_business=6,
        business_type="llc",
        is_startup=False,
        has_physical_location=True,
        annual_revenue=900_000,
        amount=80_000,
        term_months=60,
        equipment_type="Excavator",
        equipment_year=2022,
        equipment_condition="used",
        down_payment=12_000,
        is_private_party=False,
        fico=740,
        has_personal_guarantor=True,
        is_homeowner=True,
        is_us_citizen=True,
        paynet_score=700,
        transunion_score=720,
        as_of_year=2025,
    )
    base.update(overrides)
    return ApplicationContext(**base)


def make_application_payload(**overrides: Any) -> dict[str, Any]:
    """A valid POST /api/applications body for a strong construction borrower."""
    payload: dict[str, Any] = {
        "external_ref": "APP-TEST",
        "business": {
            "legal_name": "Acme Builders LLC",
            "industry": "Construction",
            "state": "TX",
            "years_in_business": 6,
            "business_type": "llc",
            "annual_revenue": 900_000,
        },
        "guarantors": [
            {"name": "Jane Doe", "fico": 740, "is_homeowner": True, "is_us_citizen": True}
        ],
        "business_credit": {"paynet_score": 700, "transunion_score": 720},
        "loan_request": {
            "amount": 80_000,
            "term_months": 60,
            "equipment_type": "Excavator",
            "equipment_year": 2022,
            "down_payment": 12_000,
        },
    }
    payload.update(overrides)
    return payload
