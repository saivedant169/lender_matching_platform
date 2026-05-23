"""Underwriting run results.

A MatchRun is one execution of the underwriting workflow for an application. It
produces one MatchResult per lender, and each result carries the full per-criterion
breakdown (CriterionResult) so the UI can explain exactly what met/failed and why.
Lender/program names are snapshotted onto results so historical runs stay readable
even if a policy is later edited.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..enums import RunStatus
from .base import Base, TimestampMixin


class MatchRun(Base, TimestampMixin):
    __tablename__ = "match_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str] = mapped_column(String(20), default=RunStatus.pending.value)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    error: Mapped[Optional[str]] = mapped_column(Text, default=None)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    application: Mapped["Application"] = relationship(back_populates="runs")
    results: Mapped[list["MatchResult"]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="desc(MatchResult.fit_score)",
    )


class MatchResult(Base):
    __tablename__ = "match_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("match_runs.id", ondelete="CASCADE"), index=True
    )
    lender_id: Mapped[int] = mapped_column(ForeignKey("lenders.id"), index=True)
    lender_name: Mapped[str] = mapped_column(String(200))
    eligible: Mapped[bool] = mapped_column(Boolean, default=False)
    best_program_id: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    best_program_name: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    rate: Mapped[Optional[str]] = mapped_column(String(80), default=None)
    fit_score: Mapped[float] = mapped_column(Float, default=0.0)
    # Short headline summary, e.g. "Eligible · A Rate" or "2 criteria not met".
    summary: Mapped[Optional[str]] = mapped_column(Text, default=None)

    run: Mapped["MatchRun"] = relationship(back_populates="results")
    criteria: Mapped[list["CriterionResult"]] = relationship(
        back_populates="result",
        cascade="all, delete-orphan",
        order_by="CriterionResult.id",
    )


class CriterionResult(Base):
    """One evaluated rule against the chosen/closest program of a lender."""

    __tablename__ = "criterion_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    result_id: Mapped[int] = mapped_column(
        ForeignKey("match_results.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    program_name: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    rule_type: Mapped[str] = mapped_column(String(60))
    label: Mapped[str] = mapped_column(String(160))
    passed: Mapped[bool] = mapped_column(Boolean)
    is_hard: Mapped[bool] = mapped_column(Boolean, default=True)
    required: Mapped[Optional[str]] = mapped_column(String(255), default=None)
    actual: Mapped[Optional[str]] = mapped_column(String(255), default=None)
    message: Mapped[str] = mapped_column(Text)

    result: Mapped["MatchResult"] = relationship(back_populates="criteria")
