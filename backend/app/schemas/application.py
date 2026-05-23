"""Request/response schemas for loan applications and their components."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..enums import ApplicationStatus, BusinessType, EquipmentCondition


class BusinessIn(BaseModel):
    legal_name: str
    industry: str
    state: str = Field(min_length=2, max_length=2)
    years_in_business: float = Field(default=0.0, ge=0)
    annual_revenue: Optional[float] = Field(default=None, ge=0)
    business_type: BusinessType = BusinessType.llc
    is_startup: bool = False
    has_physical_location: bool = True

    @field_validator("state")
    @classmethod
    def _upper_state(cls, v: str) -> str:
        return v.strip().upper()


class GuarantorIn(BaseModel):
    name: Optional[str] = None
    ownership_pct: float = Field(default=100.0, ge=0, le=100)
    fico: Optional[int] = Field(default=None, ge=300, le=850)
    is_homeowner: bool = False
    is_us_citizen: bool = True
    has_bankruptcy: bool = False
    bankruptcy_discharge_years: Optional[float] = Field(default=None, ge=0)
    has_judgments: bool = False
    has_foreclosures: bool = False
    has_repossessions: bool = False
    has_tax_liens: bool = False
    has_recent_collections: bool = False
    revolving_balance: Optional[float] = Field(default=None, ge=0)
    unsecured_debt: Optional[float] = Field(default=None, ge=0)


class BusinessCreditIn(BaseModel):
    paynet_score: Optional[int] = Field(default=None, ge=0, le=900)
    transunion_score: Optional[int] = Field(default=None, ge=300, le=850)
    comparable_credit_amount: Optional[float] = Field(default=None, ge=0)
    trade_lines: Optional[int] = Field(default=None, ge=0)


class LoanRequestIn(BaseModel):
    amount: float = Field(gt=0)
    term_months: int = Field(gt=0, le=120)
    equipment_type: str
    equipment_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    equipment_condition: Optional[EquipmentCondition] = None
    equipment_description: Optional[str] = None
    down_payment: float = Field(default=0.0, ge=0)
    is_private_party: bool = False
    is_titled: bool = False


class ApplicationCreate(BaseModel):
    external_ref: Optional[str] = None
    business: BusinessIn
    guarantors: list[GuarantorIn] = Field(default_factory=list)
    business_credit: BusinessCreditIn = Field(default_factory=BusinessCreditIn)
    loan_request: LoanRequestIn


class ApplicationUpdate(BaseModel):
    """Partial update. Any component supplied fully replaces the stored one."""

    external_ref: Optional[str] = None
    status: Optional[ApplicationStatus] = None
    business: Optional[BusinessIn] = None
    guarantors: Optional[list[GuarantorIn]] = None
    business_credit: Optional[BusinessCreditIn] = None
    loan_request: Optional[LoanRequestIn] = None


# ---- Output schemas (ORM -> JSON) -------------------------------------------


class _ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class BusinessOut(_ORMModel, BusinessIn):
    id: int


class GuarantorOut(_ORMModel, GuarantorIn):
    id: int


class BusinessCreditOut(_ORMModel, BusinessCreditIn):
    id: int


class LoanRequestOut(_ORMModel, LoanRequestIn):
    id: int


class ApplicationOut(_ORMModel):
    id: int
    status: str
    external_ref: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    business: Optional[BusinessOut] = None
    guarantors: list[GuarantorOut] = Field(default_factory=list)
    business_credit: Optional[BusinessCreditOut] = None
    loan_request: Optional[LoanRequestOut] = None


class ApplicationSummary(BaseModel):
    """Lightweight row for list views (built manually from an Application)."""

    id: int
    status: str
    external_ref: Optional[str] = None
    created_at: Optional[datetime] = None
    business_name: Optional[str] = None
    industry: Optional[str] = None
    state: Optional[str] = None
    amount: Optional[float] = None
