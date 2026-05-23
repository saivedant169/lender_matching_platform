"""Lender policy management: view, create and edit lenders, programs and rules.

This is the API behind the policy screen. Because a rule is just ``rule_type`` +
``params``, the same handful of endpoints can express any policy, and ``/rule-types``
tells the UI which checks exist and what parameters each one takes.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import crud
from ..database import get_db
from ..models import Lender, Program, Rule
from ..rules import known_rule_types, registry_info
from ..schemas.lender import (
    LenderIn,
    LenderOut,
    LenderSummary,
    LenderUpdate,
    ProgramIn,
    ProgramOut,
    ProgramUpdate,
    RuleIn,
    RuleOut,
    RuleTypeInfo,
    RuleUpdate,
)

router = APIRouter(prefix="/api/lenders", tags=["Lenders & Policies"])


# ---- helpers ----------------------------------------------------------------


def _lender_out(lender: Lender) -> LenderOut:
    """Serialize a lender with its programs and *lender-wide* rules separated."""
    return LenderOut(
        id=lender.id,
        name=lender.name,
        slug=lender.slug,
        active=lender.active,
        description=lender.description,
        source_document=lender.source_document,
        contact=lender.contact or {},
        programs=[ProgramOut.model_validate(p) for p in lender.programs],
        rules=[
            RuleOut.model_validate(r) for r in lender.rules if r.program_id is None
        ],
    )


def _validate_rule_type(rule_type: str) -> None:
    if rule_type not in known_rule_types():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown rule_type '{rule_type}'. Known types: {known_rule_types()}",
        )


def _get_lender(db: Session, lender_id: int) -> Lender:
    lender = db.get(Lender, lender_id)
    if lender is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Lender {lender_id} not found")
    return lender


def _get_program(db: Session, program_id: int) -> Program:
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Program {program_id} not found")
    return program


def _get_rule(db: Session, rule_id: int) -> Rule:
    rule = db.get(Rule, rule_id)
    if rule is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Rule {rule_id} not found")
    return rule


# ---- registry ---------------------------------------------------------------


@router.get("/rule-types", response_model=list[RuleTypeInfo])
def list_rule_types():
    """Catalog of every registered rule type and its parameters (drives the editor)."""
    return registry_info()


# ---- lenders ----------------------------------------------------------------


@router.get("", response_model=list[LenderSummary])
def list_lenders(db: Session = Depends(get_db)):
    return db.query(Lender).order_by(Lender.name).all()


@router.get("/{lender_id}", response_model=LenderOut)
def get_lender(lender_id: int, db: Session = Depends(get_db)):
    return _lender_out(_get_lender(db, lender_id))


@router.post("", response_model=LenderOut, status_code=status.HTTP_201_CREATED)
def create_lender(payload: LenderIn, db: Session = Depends(get_db)):
    try:
        lender = crud.create_lender(db, payload)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Lender slug '{payload.slug}' already exists"
        )
    return _lender_out(lender)


@router.patch("/{lender_id}", response_model=LenderOut)
def update_lender(lender_id: int, payload: LenderUpdate, db: Session = Depends(get_db)):
    return _lender_out(crud.update_lender(db, _get_lender(db, lender_id), payload))


@router.delete("/{lender_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lender(lender_id: int, db: Session = Depends(get_db)):
    db.delete(_get_lender(db, lender_id))
    db.commit()


# ---- programs ---------------------------------------------------------------


@router.post(
    "/{lender_id}/programs", response_model=ProgramOut, status_code=status.HTTP_201_CREATED
)
def create_program(lender_id: int, payload: ProgramIn, db: Session = Depends(get_db)):
    lender = _get_lender(db, lender_id)
    for rule in payload.rules:
        _validate_rule_type(rule.rule_type)
    program = crud.create_program(db, lender, payload)
    return ProgramOut.model_validate(program)


@router.patch("/programs/{program_id}", response_model=ProgramOut)
def update_program(
    program_id: int, payload: ProgramUpdate, db: Session = Depends(get_db)
):
    program = crud.update_program(db, _get_program(db, program_id), payload)
    return ProgramOut.model_validate(program)


@router.delete("/programs/{program_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_program(program_id: int, db: Session = Depends(get_db)):
    db.delete(_get_program(db, program_id))
    db.commit()


# ---- rules ------------------------------------------------------------------


@router.post(
    "/{lender_id}/rules", response_model=RuleOut, status_code=status.HTTP_201_CREATED
)
def create_rule(lender_id: int, payload: RuleIn, db: Session = Depends(get_db)):
    lender = _get_lender(db, lender_id)
    _validate_rule_type(payload.rule_type)
    if payload.program_id is not None:
        program = _get_program(db, payload.program_id)
        if program.lender_id != lender.id:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "program_id does not belong to this lender",
            )
    return RuleOut.model_validate(crud.create_rule(db, lender, payload))


@router.patch("/rules/{rule_id}", response_model=RuleOut)
def update_rule(rule_id: int, payload: RuleUpdate, db: Session = Depends(get_db)):
    if payload.rule_type is not None:
        _validate_rule_type(payload.rule_type)
    return RuleOut.model_validate(crud.update_rule(db, _get_rule(db, rule_id), payload))


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    db.delete(_get_rule(db, rule_id))
    db.commit()
