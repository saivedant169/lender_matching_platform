"""Request/response schemas for the lender policy catalog.

These power the policy-management UI: viewing a lender's programs and rules, and
editing/adding them. A rule is fully described by its ``rule_type`` + ``params``,
so the editor is generic across all check types.
"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class _ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---- Rules ------------------------------------------------------------------


class RuleIn(BaseModel):
    rule_type: str
    params: dict[str, Any] = Field(default_factory=dict)
    label: Optional[str] = None
    message_template: Optional[str] = None
    weight: float = 1.0
    hard: bool = True
    active: bool = True
    sort_order: int = 0
    # null -> lender-wide rule; otherwise scoped to this program.
    program_id: Optional[int] = None


class RuleUpdate(BaseModel):
    rule_type: Optional[str] = None
    params: Optional[dict[str, Any]] = None
    label: Optional[str] = None
    message_template: Optional[str] = None
    weight: Optional[float] = None
    hard: Optional[bool] = None
    active: Optional[bool] = None
    sort_order: Optional[int] = None
    program_id: Optional[int] = None


class RuleOut(_ORMModel):
    id: int
    lender_id: int
    program_id: Optional[int] = None
    rule_type: str
    params: dict[str, Any]
    label: Optional[str] = None
    message_template: Optional[str] = None
    weight: float
    hard: bool
    active: bool
    sort_order: int


# ---- Programs ---------------------------------------------------------------


class ProgramIn(BaseModel):
    name: str
    family: Optional[str] = None
    tier_rank: int = 1
    rate: Optional[str] = None
    description: Optional[str] = None
    active: bool = True
    sort_order: int = 0
    rules: list[RuleIn] = Field(default_factory=list)


class ProgramUpdate(BaseModel):
    name: Optional[str] = None
    family: Optional[str] = None
    tier_rank: Optional[int] = None
    rate: Optional[str] = None
    description: Optional[str] = None
    active: Optional[bool] = None
    sort_order: Optional[int] = None


class ProgramOut(_ORMModel):
    id: int
    lender_id: int
    name: str
    family: Optional[str] = None
    tier_rank: int
    rate: Optional[str] = None
    description: Optional[str] = None
    active: bool
    sort_order: int
    rules: list[RuleOut] = Field(default_factory=list)


# ---- Lenders ----------------------------------------------------------------


class LenderIn(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    contact: dict[str, Any] = Field(default_factory=dict)
    source_document: Optional[str] = None
    active: bool = True


class LenderUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    contact: Optional[dict[str, Any]] = None
    source_document: Optional[str] = None
    active: Optional[bool] = None


class LenderSummary(_ORMModel):
    id: int
    name: str
    slug: str
    active: bool
    description: Optional[str] = None
    source_document: Optional[str] = None


class LenderOut(LenderSummary):
    contact: dict[str, Any] = Field(default_factory=dict)
    programs: list[ProgramOut] = Field(default_factory=list)
    # Lender-wide rules (program_id is null).
    rules: list[RuleOut] = Field(default_factory=list)


# ---- Rule registry introspection (drives the generic rule editor) -----------


class RuleParamSpec(BaseModel):
    name: str
    type: str
    required: bool = True
    description: Optional[str] = None


class RuleTypeInfo(BaseModel):
    rule_type: str
    label: str
    description: str
    params: list[RuleParamSpec] = Field(default_factory=list)
