"""Lender catalog: lenders, their programs/tiers, and the rules that gate them.

A lender's credit policy is modeled as data, not code:

    Lender ──< Program (a named tier, e.g. "A Rate", "Standard · Tier 1")
       │
       └──< Rule  (a typed, parameterized check)

A rule attached to a *program* applies only to that program. A rule with
``program_id IS NULL`` is **lender-wide** and applies to every program (used for
blanket exclusions such as restricted states or industries). The effective rule
set for a program is therefore ``lender-wide rules + that program's rules``.
"""
from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin


class Lender(Base, TimestampMixin):
    __tablename__ = "lenders"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    contact: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    source_document: Mapped[Optional[str]] = mapped_column(String(255), default=None)

    programs: Mapped[list["Program"]] = relationship(
        back_populates="lender",
        cascade="all, delete-orphan",
        order_by="Program.sort_order, Program.tier_rank",
    )
    rules: Mapped[list["Rule"]] = relationship(
        back_populates="lender", cascade="all, delete-orphan"
    )


class Program(Base, TimestampMixin):
    """A single matchable program / tier within a lender's policy."""

    __tablename__ = "programs"

    id: Mapped[int] = mapped_column(primary_key=True)
    lender_id: Mapped[int] = mapped_column(
        ForeignKey("lenders.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    # ``family`` groups tiers that belong to the same program so the engine can
    # report the *best* tier a borrower qualifies for within a family.
    family: Mapped[Optional[str]] = mapped_column(String(120), default=None)
    # Lower rank == stronger tier (Tier 1 better than Tier 2). Used for tie-breaks.
    tier_rank: Mapped[int] = mapped_column(Integer, default=1)
    rate: Mapped[Optional[str]] = mapped_column(String(80), default=None)
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    lender: Mapped["Lender"] = relationship(back_populates="programs")
    rules: Mapped[list["Rule"]] = relationship(
        back_populates="program",
        cascade="all, delete-orphan",
        order_by="Rule.sort_order",
    )


class Rule(Base, TimestampMixin):
    """A typed, parameterized credit check.

    ``rule_type`` selects an evaluator from the rule registry; ``params`` holds
    that evaluator's configuration (thresholds, lists, etc.). Editing a policy is
    therefore a data change — no code change required.
    """

    __tablename__ = "rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    lender_id: Mapped[int] = mapped_column(
        ForeignKey("lenders.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True, default=None
    )
    rule_type: Mapped[str] = mapped_column(String(60), nullable=False)
    params: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # A human-friendly label for UI ("Minimum FICO"); falls back to the rule type.
    label: Mapped[Optional[str]] = mapped_column(String(160), default=None)
    # Optional override for the failure message; otherwise the evaluator builds one.
    message_template: Mapped[Optional[str]] = mapped_column(Text, default=None)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    # Hard rules gate eligibility; soft rules only influence the fit score.
    hard: Mapped[bool] = mapped_column(Boolean, default=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    lender: Mapped["Lender"] = relationship(back_populates="rules")
    program: Mapped[Optional["Program"]] = relationship(back_populates="rules")
