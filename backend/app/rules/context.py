"""ApplicationContext — the normalized, feature-derived view a rule evaluates against.

Evaluators never touch ORM models directly; they read this flat, derived structure.
That keeps evaluators pure and trivially unit-testable, and it's where the workflow's
"derive features" step lives (equipment age, net financed, conservative FICO, etc.).

Guarantor aggregation is deliberately *conservative* (worst-case underwriting):
  * FICO            -> the **minimum** across guarantors
  * derogatory flags -> logical **OR** (any guarantor's flag trips it)
  * citizenship      -> **all** guarantors must be citizens
  * homeownership    -> True if **any** guarantor owns a home
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:  # pragma: no cover
    from ..models import Application

# Keywords that classify a deal as trucking/transportation for the purpose of
# trucking-specific rules and exclusions.
TRUCKING_KEYWORDS = (
    "truck",
    "trucking",
    "otr",
    "over the road",
    "freight",
    "hauling",
    "haul",
    "logging",
    "reefer",
    "semi",
    "class 8",
    "tractor",
    "dump truck",
)


def normalize(value: Optional[str]) -> str:
    return (value or "").strip().lower()


@dataclass
class ApplicationContext:
    # --- Business -------------------------------------------------------------
    industry: str
    state: str
    years_in_business: float
    business_type: str
    is_startup: bool
    has_physical_location: bool
    annual_revenue: Optional[float] = None

    # --- Loan request ---------------------------------------------------------
    amount: float = 0.0
    term_months: int = 0
    equipment_type: str = ""
    equipment_year: Optional[int] = None
    equipment_condition: Optional[str] = None
    down_payment: float = 0.0
    is_private_party: bool = False
    is_titled: bool = False

    # --- Guarantor aggregate --------------------------------------------------
    fico: Optional[int] = None
    has_personal_guarantor: bool = False
    is_homeowner: bool = False
    is_us_citizen: bool = True
    has_bankruptcy: bool = False
    bankruptcy_discharge_years: Optional[float] = None
    has_judgments: bool = False
    has_foreclosures: bool = False
    has_repossessions: bool = False
    has_tax_liens: bool = False
    has_recent_collections: bool = False
    revolving_balance: Optional[float] = None
    unsecured_debt: Optional[float] = None

    # --- Business credit ------------------------------------------------------
    paynet_score: Optional[int] = None
    transunion_score: Optional[int] = None
    comparable_credit_amount: Optional[float] = None
    trade_lines: Optional[int] = None

    # --- Reference ------------------------------------------------------------
    as_of_year: int = field(default_factory=lambda: datetime.now(timezone.utc).year)

    # --- Derived features (computed on demand) --------------------------------
    @property
    def equipment_age(self) -> Optional[int]:
        if self.equipment_year is None:
            return None
        return max(0, self.as_of_year - self.equipment_year)

    @property
    def net_financed(self) -> float:
        return max(0.0, self.amount - (self.down_payment or 0.0))

    @property
    def down_payment_pct(self) -> float:
        if self.amount <= 0:
            return 0.0
        return round(100.0 * (self.down_payment or 0.0) / self.amount, 2)

    @property
    def has_paynet(self) -> bool:
        return self.paynet_score is not None

    @property
    def has_fico(self) -> bool:
        return self.fico is not None

    @property
    def is_trucking(self) -> bool:
        haystack = normalize(f"{self.industry} {self.equipment_type}")
        return any(keyword in haystack for keyword in TRUCKING_KEYWORDS)

    @property
    def comparable_credit_pct(self) -> Optional[float]:
        """Largest comparable credit as a percentage of the requested amount."""
        if self.comparable_credit_amount is None or self.amount <= 0:
            return None
        return round(100.0 * self.comparable_credit_amount / self.amount, 2)

    @classmethod
    def from_application(
        cls, application: "Application", as_of_year: Optional[int] = None
    ) -> "ApplicationContext":
        """Build a context from an ORM Application, aggregating guarantors."""
        biz = application.business
        loan = application.loan_request
        credit = application.business_credit
        guarantors = list(application.guarantors or [])

        ficos = [g.fico for g in guarantors if g.fico is not None]
        discharge_years = [
            g.bankruptcy_discharge_years
            for g in guarantors
            if g.bankruptcy_discharge_years is not None
        ]

        def _sum(attr: str) -> Optional[float]:
            vals = [getattr(g, attr) for g in guarantors if getattr(g, attr) is not None]
            return sum(vals) if vals else None

        return cls(
            industry=biz.industry if biz else "",
            state=(biz.state if biz else "") or "",
            years_in_business=biz.years_in_business if biz else 0.0,
            business_type=biz.business_type if biz else "",
            is_startup=biz.is_startup if biz else False,
            has_physical_location=biz.has_physical_location if biz else True,
            annual_revenue=biz.annual_revenue if biz else None,
            amount=loan.amount if loan else 0.0,
            term_months=loan.term_months if loan else 0,
            equipment_type=loan.equipment_type if loan else "",
            equipment_year=loan.equipment_year if loan else None,
            equipment_condition=loan.equipment_condition if loan else None,
            down_payment=loan.down_payment if loan else 0.0,
            is_private_party=loan.is_private_party if loan else False,
            is_titled=loan.is_titled if loan else False,
            fico=min(ficos) if ficos else None,
            has_personal_guarantor=bool(ficos) or bool(guarantors),
            is_homeowner=any(g.is_homeowner for g in guarantors),
            is_us_citizen=all(g.is_us_citizen for g in guarantors) if guarantors else True,
            has_bankruptcy=any(g.has_bankruptcy for g in guarantors),
            bankruptcy_discharge_years=min(discharge_years) if discharge_years else None,
            has_judgments=any(g.has_judgments for g in guarantors),
            has_foreclosures=any(g.has_foreclosures for g in guarantors),
            has_repossessions=any(g.has_repossessions for g in guarantors),
            has_tax_liens=any(g.has_tax_liens for g in guarantors),
            has_recent_collections=any(g.has_recent_collections for g in guarantors),
            revolving_balance=_sum("revolving_balance"),
            unsecured_debt=_sum("unsecured_debt"),
            paynet_score=credit.paynet_score if credit else None,
            transunion_score=credit.transunion_score if credit else None,
            comparable_credit_amount=credit.comparable_credit_amount if credit else None,
            trade_lines=credit.trade_lines if credit else None,
            as_of_year=as_of_year or datetime.now(timezone.utc).year,
        )
