"""Response schemas for underwriting runs and match results."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class _ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CriterionResultOut(_ORMModel):
    program_id: Optional[int] = None
    program_name: Optional[str] = None
    rule_type: str
    label: str
    passed: bool
    is_hard: bool
    required: Optional[str] = None
    actual: Optional[str] = None
    message: str


class MatchResultOut(_ORMModel):
    id: int
    lender_id: int
    lender_name: str
    eligible: bool
    best_program_id: Optional[int] = None
    best_program_name: Optional[str] = None
    rate: Optional[str] = None
    fit_score: float
    summary: Optional[str] = None
    criteria: list[CriterionResultOut] = Field(default_factory=list)


class MatchRunSummary(_ORMModel):
    id: int
    application_id: int
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    summary: dict[str, Any] = Field(default_factory=dict)


class MatchRunOut(MatchRunSummary):
    results: list[MatchResultOut] = Field(default_factory=list)
