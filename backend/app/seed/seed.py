"""Seed the lender catalog from the normalized guideline data.

``seed_lenders`` is idempotent: it does nothing if lenders already exist (unless
``force=True``). Every rule_type in the seed is validated against the registry first,
so a typo fails loudly here instead of silently at match time.

Run standalone to (re)build a local database:

    python -m app.seed.seed --force
"""
from __future__ import annotations

import argparse
from typing import Any

from sqlalchemy.orm import Session

from ..models import Lender, Program, Rule
from ..rules import known_rule_types
from .lender_data import LENDERS


def validate_seed() -> None:
    """Ensure every rule_type used in the seed has a registered evaluator."""
    known = set(known_rule_types())
    problems: list[str] = []
    for lender in LENDERS:
        scopes = [("lender-wide", lender.get("rules", []))]
        scopes += [(p["name"], p.get("rules", [])) for p in lender["programs"]]
        for scope, rules in scopes:
            for rule in rules:
                if rule["rule_type"] not in known:
                    problems.append(f"{lender['slug']} [{scope}]: unknown rule_type "
                                    f"'{rule['rule_type']}'")
    if problems:
        raise ValueError("Invalid seed data:\n  " + "\n  ".join(problems))


def _make_rule(lender_id: int, program_id: int | None, data: dict[str, Any], order: int) -> Rule:
    return Rule(
        lender_id=lender_id,
        program_id=program_id,
        rule_type=data["rule_type"],
        params=data.get("params", {}),
        label=data.get("label"),
        message_template=data.get("message_template"),
        weight=data.get("weight", 1.0),
        hard=data.get("hard", True),
        active=True,
        sort_order=order,
    )


def seed_lenders(db: Session, *, force: bool = False) -> int:
    """Create lenders/programs/rules. Returns the number of lenders created."""
    validate_seed()

    if force:
        for lender in db.query(Lender).all():
            db.delete(lender)  # cascades to programs and rules
        db.commit()
    elif db.query(Lender).count() > 0:
        return 0

    created = 0
    for data in LENDERS:
        lender = Lender(
            name=data["name"],
            slug=data["slug"],
            description=data.get("description"),
            contact=data.get("contact", {}),
            source_document=data.get("source_document"),
            active=True,
        )
        db.add(lender)
        db.flush()  # assign lender.id

        for i, rule in enumerate(data.get("rules", [])):
            db.add(_make_rule(lender.id, None, rule, i))

        for program_data in data["programs"]:
            program = Program(
                lender_id=lender.id,
                name=program_data["name"],
                family=program_data.get("family"),
                tier_rank=program_data.get("tier_rank", 1),
                rate=program_data.get("rate"),
                description=program_data.get("description"),
                active=True,
                sort_order=program_data.get("sort_order", 0),
            )
            db.add(program)
            db.flush()  # assign program.id
            for j, rule in enumerate(program_data.get("rules", [])):
                db.add(_make_rule(lender.id, program.id, rule, j))

        created += 1

    db.commit()
    return created


def main() -> None:  # pragma: no cover - operational entrypoint
    parser = argparse.ArgumentParser(description="Seed the lender catalog.")
    parser.add_argument("--force", action="store_true", help="Wipe and re-seed lenders.")
    args = parser.parse_args()

    from ..database import SessionLocal, engine
    from ..models import Base

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        count = seed_lenders(db, force=args.force)
    print(f"Seeded {count} lender(s)." if count else "Lenders already present; nothing to do.")


if __name__ == "__main__":  # pragma: no cover
    main()
