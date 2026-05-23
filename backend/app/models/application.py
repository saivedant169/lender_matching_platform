"""Loan application and its component entities.

An Application is the aggregate root. Its components mirror the underwriting data
model: the borrowing Business, one or more personal Guarantors, the BusinessCredit
profile, and the LoanRequest itself.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..enums import ApplicationStatus, BusinessType
from .base import Base, TimestampMixin


class Application(Base, TimestampMixin):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(20), default=ApplicationStatus.draft.value)
    external_ref: Mapped[Optional[str]] = mapped_column(String(100), default=None)

    business: Mapped[Optional["Business"]] = relationship(
        back_populates="application", uselist=False, cascade="all, delete-orphan"
    )
    guarantors: Mapped[list["Guarantor"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    business_credit: Mapped[Optional["BusinessCredit"]] = relationship(
        back_populates="application", uselist=False, cascade="all, delete-orphan"
    )
    loan_request: Mapped[Optional["LoanRequest"]] = relationship(
        back_populates="application", uselist=False, cascade="all, delete-orphan"
    )
    runs: Mapped[list["MatchRun"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="desc(MatchRun.id)",
    )


class Business(Base, TimestampMixin):
    __tablename__ = "businesses"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True, index=True
    )
    legal_name: Mapped[str] = mapped_column(String(200))
    industry: Mapped[str] = mapped_column(String(120))
    state: Mapped[str] = mapped_column(String(2))
    years_in_business: Mapped[float] = mapped_column(Float, default=0.0)
    annual_revenue: Mapped[Optional[float]] = mapped_column(Float, default=None)
    business_type: Mapped[str] = mapped_column(String(30), default=BusinessType.llc.value)
    is_startup: Mapped[bool] = mapped_column(Boolean, default=False)
    has_physical_location: Mapped[bool] = mapped_column(Boolean, default=True)

    application: Mapped["Application"] = relationship(back_populates="business")


class Guarantor(Base, TimestampMixin):
    """A personal guarantor: FICO and credit-history flags."""

    __tablename__ = "guarantors"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    ownership_pct: Mapped[float] = mapped_column(Float, default=100.0)
    fico: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    is_homeowner: Mapped[bool] = mapped_column(Boolean, default=False)
    is_us_citizen: Mapped[bool] = mapped_column(Boolean, default=True)
    has_bankruptcy: Mapped[bool] = mapped_column(Boolean, default=False)
    bankruptcy_discharge_years: Mapped[Optional[float]] = mapped_column(Float, default=None)
    has_judgments: Mapped[bool] = mapped_column(Boolean, default=False)
    has_foreclosures: Mapped[bool] = mapped_column(Boolean, default=False)
    has_repossessions: Mapped[bool] = mapped_column(Boolean, default=False)
    has_tax_liens: Mapped[bool] = mapped_column(Boolean, default=False)
    has_recent_collections: Mapped[bool] = mapped_column(Boolean, default=False)
    revolving_balance: Mapped[Optional[float]] = mapped_column(Float, default=None)
    unsecured_debt: Mapped[Optional[float]] = mapped_column(Float, default=None)

    application: Mapped["Application"] = relationship(back_populates="guarantors")


class BusinessCredit(Base, TimestampMixin):
    """Business credit profile: PayNet / TransUnion scores and trade-line data."""

    __tablename__ = "business_credit"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True, index=True
    )
    paynet_score: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    transunion_score: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    # Largest comparable installment credit reported (used for "comparable borrowing").
    comparable_credit_amount: Mapped[Optional[float]] = mapped_column(Float, default=None)
    trade_lines: Mapped[Optional[int]] = mapped_column(Integer, default=None)

    application: Mapped["Application"] = relationship(back_populates="business_credit")


class LoanRequest(Base, TimestampMixin):
    __tablename__ = "loan_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True, index=True
    )
    amount: Mapped[float] = mapped_column(Float)
    term_months: Mapped[int] = mapped_column(Integer)
    equipment_type: Mapped[str] = mapped_column(String(120))
    equipment_year: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    equipment_condition: Mapped[Optional[str]] = mapped_column(String(20), default=None)
    equipment_description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    down_payment: Mapped[float] = mapped_column(Float, default=0.0)
    is_private_party: Mapped[bool] = mapped_column(Boolean, default=False)
    is_titled: Mapped[bool] = mapped_column(Boolean, default=False)

    application: Mapped["Application"] = relationship(back_populates="loan_request")
