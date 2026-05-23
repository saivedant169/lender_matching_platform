"""Persistence helpers for applications and the lender policy catalog.

Kept separate from the API routers so the HTTP layer stays thin and the same
operations can be reused from tests or scripts.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from .enums import ApplicationStatus
from .models import (
    Application,
    Business,
    BusinessCredit,
    Guarantor,
    Lender,
    LoanRequest,
    Program,
    Rule,
)
from .schemas.application import (
    ApplicationCreate,
    ApplicationSummary,
    ApplicationUpdate,
    BusinessCreditIn,
    BusinessIn,
    GuarantorIn,
    LoanRequestIn,
)
from .schemas.lender import (
    LenderIn,
    LenderUpdate,
    ProgramIn,
    ProgramUpdate,
    RuleIn,
    RuleUpdate,
)


# ---- Application builders ---------------------------------------------------


def _business(data: BusinessIn) -> Business:
    return Business(**data.model_dump(mode="json"))


def _guarantor(data: GuarantorIn) -> Guarantor:
    return Guarantor(**data.model_dump(mode="json"))


def _credit(data: BusinessCreditIn) -> BusinessCredit:
    return BusinessCredit(**data.model_dump(mode="json"))


def _loan(data: LoanRequestIn) -> LoanRequest:
    return LoanRequest(**data.model_dump(mode="json"))


def create_application(db: Session, data: ApplicationCreate) -> Application:
    application = Application(
        external_ref=data.external_ref,
        status=ApplicationStatus.submitted.value,
        business=_business(data.business),
        guarantors=[_guarantor(g) for g in data.guarantors],
        business_credit=_credit(data.business_credit),
        loan_request=_loan(data.loan_request),
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


def update_application(
    db: Session, application: Application, data: ApplicationUpdate
) -> Application:
    if data.external_ref is not None:
        application.external_ref = data.external_ref
    if data.status is not None:
        application.status = data.status.value
    if data.business is not None:
        application.business = _business(data.business)
    if data.guarantors is not None:
        application.guarantors = [_guarantor(g) for g in data.guarantors]
    if data.business_credit is not None:
        application.business_credit = _credit(data.business_credit)
    if data.loan_request is not None:
        application.loan_request = _loan(data.loan_request)
    db.commit()
    db.refresh(application)
    return application


def application_summary(application: Application) -> ApplicationSummary:
    biz = application.business
    loan = application.loan_request
    return ApplicationSummary(
        id=application.id,
        status=application.status,
        external_ref=application.external_ref,
        created_at=application.created_at,
        business_name=biz.legal_name if biz else None,
        industry=biz.industry if biz else None,
        state=biz.state if biz else None,
        amount=loan.amount if loan else None,
    )


# ---- Lender / program / rule builders ---------------------------------------


def create_lender(db: Session, data: LenderIn) -> Lender:
    lender = Lender(**data.model_dump(mode="json"))
    db.add(lender)
    db.commit()
    db.refresh(lender)
    return lender


def update_lender(db: Session, lender: Lender, data: LenderUpdate) -> Lender:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(lender, field, value)
    db.commit()
    db.refresh(lender)
    return lender


def create_program(db: Session, lender: Lender, data: ProgramIn) -> Program:
    program = Program(
        lender_id=lender.id,
        name=data.name,
        family=data.family,
        tier_rank=data.tier_rank,
        rate=data.rate,
        description=data.description,
        active=data.active,
        sort_order=data.sort_order,
    )
    db.add(program)
    db.flush()
    for order, rule in enumerate(data.rules):
        db.add(_build_rule(lender.id, program.id, rule, order))
    db.commit()
    db.refresh(program)
    return program


def update_program(db: Session, program: Program, data: ProgramUpdate) -> Program:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(program, field, value)
    db.commit()
    db.refresh(program)
    return program


def _build_rule(lender_id: int, program_id: int | None, data: RuleIn, order: int) -> Rule:
    return Rule(
        lender_id=lender_id,
        program_id=program_id,
        rule_type=data.rule_type,
        params=data.params,
        label=data.label,
        message_template=data.message_template,
        weight=data.weight,
        hard=data.hard,
        active=data.active,
        sort_order=data.sort_order or order,
    )


def create_rule(db: Session, lender: Lender, data: RuleIn) -> Rule:
    rule = _build_rule(lender.id, data.program_id, data, order=0)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


def update_rule(db: Session, rule: Rule, data: RuleUpdate) -> Rule:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)
    db.commit()
    db.refresh(rule)
    return rule
