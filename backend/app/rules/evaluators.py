"""Concrete rule evaluators.

Each class is registered under a ``rule_type`` and is fully driven by ``params``,
so the same code models every lender. To add a new kind of check, write one class
here and decorate it with ``@register`` — nothing else in the system changes.

Conventions
-----------
* ``strength`` is 0..1 and feeds the fit score. For threshold checks it is graded:
  meeting a minimum exactly scores ~0.5; clearing it comfortably approaches 1.0.
* Messages are written for a human reviewer and quote both the requirement and the
  applicant's actual value, e.g. "Minimum FICO is 700 but applicant FICO is 650."
"""
from __future__ import annotations

from typing import Any

from .base import ParamSpec, Rule, clamp01, register
from .context import ApplicationContext, normalize


def _money(value: float | int) -> str:
    return f"${value:,.0f}"


def _graded_above(actual: float, threshold: float, band: float) -> float:
    """0.5 when actual == threshold, rising toward 1.0 as it clears by ``band``."""
    if band <= 0:
        return 1.0
    return 0.5 + 0.5 * clamp01((actual - threshold) / band)


def _graded_below(actual: float, limit: float, band: float) -> float:
    """0.5 when actual == limit, rising toward 1.0 as it sits ``band`` under it."""
    if band <= 0:
        return 1.0
    return 0.5 + 0.5 * clamp01((limit - actual) / band)


def _contains_any(haystack: str, terms: list[str]) -> list[str]:
    """Return the terms that appear in ``haystack`` (lenient, plural-aware)."""
    text = normalize(haystack)
    hits = []
    for term in terms:
        nt = normalize(term)
        if not nt:
            continue
        if nt in text or nt.rstrip("s") in text:
            hits.append(term)
    return hits


# --- Credit score minimums ---------------------------------------------------


@register
class MinFicoRule(Rule):
    rule_type = "min_fico"
    label = "Minimum FICO"
    description = "Lowest acceptable personal-guarantor FICO score."
    param_specs = [ParamSpec("min", "number", True, "Minimum FICO score")]

    def evaluate(self, ctx: ApplicationContext):
        minimum = self.params["min"]
        actual = ctx.fico
        if actual is None:
            return self._result(
                passed=False,
                required=minimum,
                actual=None,
                message=f"Minimum FICO is {minimum} but no guarantor FICO was provided.",
            )
        passed = actual >= minimum
        msg = (
            f"FICO {actual} meets the {minimum} minimum."
            if passed
            else f"Minimum FICO is {minimum} but applicant FICO is {actual}."
        )
        return self._result(
            passed=passed,
            required=minimum,
            actual=actual,
            message=msg,
            strength=_graded_above(actual, minimum, 60) if passed else 0.0,
        )


@register
class MinPaynetRule(Rule):
    rule_type = "min_paynet"
    label = "Minimum PayNet"
    description = "Lowest acceptable PayNet MasterScore."
    param_specs = [ParamSpec("min", "number", True, "Minimum PayNet score")]

    def evaluate(self, ctx: ApplicationContext):
        minimum = self.params["min"]
        actual = ctx.paynet_score
        if actual is None:
            return self._result(
                passed=False,
                required=minimum,
                actual=None,
                message=f"Minimum PayNet is {minimum} but no PayNet score was provided.",
            )
        passed = actual >= minimum
        msg = (
            f"PayNet {actual} meets the {minimum} minimum."
            if passed
            else f"Minimum PayNet is {minimum} but applicant PayNet is {actual}."
        )
        return self._result(
            passed=passed,
            required=minimum,
            actual=actual,
            message=msg,
            strength=_graded_above(actual, minimum, 40) if passed else 0.0,
        )


@register
class MinTransunionRule(Rule):
    rule_type = "min_transunion"
    label = "Minimum TransUnion"
    description = "Lowest acceptable TransUnion credit score."
    param_specs = [ParamSpec("min", "number", True, "Minimum TransUnion score")]

    def evaluate(self, ctx: ApplicationContext):
        minimum = self.params["min"]
        actual = ctx.transunion_score
        if actual is None:
            return self._result(
                passed=False,
                required=minimum,
                actual=None,
                message=f"Minimum TransUnion is {minimum} but no score was provided.",
            )
        passed = actual >= minimum
        msg = (
            f"TransUnion {actual} meets the {minimum} minimum."
            if passed
            else f"Minimum TransUnion is {minimum} but applicant score is {actual}."
        )
        return self._result(
            passed=passed,
            required=minimum,
            actual=actual,
            message=msg,
            strength=_graded_above(actual, minimum, 60) if passed else 0.0,
        )


# --- Time in business / revenue ----------------------------------------------


@register
class MinTimeInBusinessRule(Rule):
    rule_type = "min_time_in_business"
    label = "Minimum time in business"
    description = "Minimum years the business must have operated."
    param_specs = [ParamSpec("min_years", "number", True, "Minimum years in business")]

    def evaluate(self, ctx: ApplicationContext):
        minimum = self.params["min_years"]
        actual = ctx.years_in_business
        passed = actual >= minimum
        msg = (
            f"{actual:g} yrs in business meets the {minimum:g}-yr minimum."
            if passed
            else f"Minimum time in business is {minimum:g} yrs but applicant has {actual:g} yrs."
        )
        return self._result(
            passed=passed,
            required=f"{minimum:g} yrs",
            actual=f"{actual:g} yrs",
            message=msg,
            strength=_graded_above(actual, minimum, max(minimum, 2)) if passed else 0.0,
        )


@register
class MinAnnualRevenueRule(Rule):
    rule_type = "min_annual_revenue"
    label = "Minimum annual revenue"
    description = "Minimum annual sales/revenue required."
    param_specs = [ParamSpec("min", "number", True, "Minimum annual revenue (USD)")]

    def evaluate(self, ctx: ApplicationContext):
        minimum = self.params["min"]
        actual = ctx.annual_revenue
        if actual is None:
            return self._result(
                passed=False,
                required=_money(minimum),
                actual=None,
                message=f"Minimum annual revenue is {_money(minimum)} but none was provided.",
            )
        passed = actual >= minimum
        msg = (
            f"Annual revenue {_money(actual)} meets the {_money(minimum)} minimum."
            if passed
            else f"Minimum annual revenue is {_money(minimum)} but applicant has {_money(actual)}."
        )
        return self._result(
            passed=passed,
            required=_money(minimum),
            actual=_money(actual),
            message=msg,
            strength=_graded_above(actual, minimum, minimum) if passed else 0.0,
        )


# --- Loan amount --------------------------------------------------------------


@register
class LoanAmountRangeRule(Rule):
    rule_type = "loan_amount_range"
    label = "Loan amount range"
    description = "Acceptable financed amount window (either bound optional)."
    param_specs = [
        ParamSpec("min", "number", False, "Minimum loan amount (USD)"),
        ParamSpec("max", "number", False, "Maximum loan amount (USD)"),
    ]

    def evaluate(self, ctx: ApplicationContext):
        lo = self.params.get("min")
        hi = self.params.get("max")
        amount = ctx.amount
        below = lo is not None and amount < lo
        above = hi is not None and amount > hi
        passed = not (below or above)
        if lo is not None and hi is not None:
            bounds = f"{_money(lo)}–{_money(hi)}"
        elif lo is not None:
            bounds = f"≥ {_money(lo)}"
        elif hi is not None:
            bounds = f"≤ {_money(hi)}"
        else:
            bounds = "any amount"
        if below:
            msg = f"Requested {_money(amount)} is below the {_money(lo)} minimum."
        elif above:
            msg = f"Requested {_money(amount)} exceeds the {_money(hi)} maximum."
        else:
            msg = f"Requested {_money(amount)} is within range ({bounds})."
        return self._result(
            passed=passed, required=bounds, actual=_money(amount), message=msg
        )


@register
class IndustryLoanCapRule(Rule):
    rule_type = "industry_loan_cap"
    label = "Industry loan cap"
    description = "Maximum loan amount that varies by industry/equipment keywords."
    param_specs = [
        ParamSpec("default_max", "number", True, "Default maximum loan amount"),
        ParamSpec(
            "overrides",
            "string[]",
            False,
            "List of {keywords:[...], max:number} entries; first match wins.",
        ),
    ]

    def evaluate(self, ctx: ApplicationContext):
        text = f"{ctx.industry} {ctx.equipment_type}"
        cap = self.params["default_max"]
        bucket = "standard"
        for override in self.params.get("overrides", []):
            if _contains_any(text, override.get("keywords", [])):
                cap = override["max"]
                bucket = ", ".join(override.get("keywords", [])) or "override"
                break
        passed = ctx.amount <= cap
        msg = (
            f"Requested {_money(ctx.amount)} is within the {_money(cap)} cap for {bucket}."
            if passed
            else f"Requested {_money(ctx.amount)} exceeds the {_money(cap)} cap for {bucket}."
        )
        return self._result(
            passed=passed, required=_money(cap), actual=_money(ctx.amount), message=msg
        )


@register
class MaxTermRule(Rule):
    rule_type = "max_term_months"
    label = "Maximum term"
    description = "Longest acceptable financing term in months."
    param_specs = [ParamSpec("max", "number", True, "Maximum term (months)")]

    def evaluate(self, ctx: ApplicationContext):
        maximum = self.params["max"]
        actual = ctx.term_months
        passed = actual <= maximum
        msg = (
            f"Term {actual} mo is within the {maximum} mo maximum."
            if passed
            else f"Maximum term is {maximum} mo but requested term is {actual} mo."
        )
        return self._result(
            passed=passed,
            required=f"{maximum} mo",
            actual=f"{actual} mo",
            message=msg,
            strength=_graded_below(actual, maximum, maximum) if passed else 0.0,
        )


@register
class MinDownPaymentRule(Rule):
    rule_type = "min_down_payment_pct"
    label = "Minimum down payment"
    description = "Minimum down payment as a percent of the loan amount."
    param_specs = [ParamSpec("min_pct", "number", True, "Minimum down payment %")]

    def evaluate(self, ctx: ApplicationContext):
        minimum = self.params["min_pct"]
        actual = ctx.down_payment_pct
        passed = actual >= minimum
        msg = (
            f"Down payment {actual:g}% meets the {minimum:g}% minimum."
            if passed
            else f"Minimum down payment is {minimum:g}% but applicant offers {actual:g}%."
        )
        return self._result(
            passed=passed,
            required=f"{minimum:g}%",
            actual=f"{actual:g}%",
            message=msg,
        )


# --- Equipment ----------------------------------------------------------------


@register
class MaxEquipmentAgeRule(Rule):
    rule_type = "max_equipment_age"
    label = "Maximum equipment age"
    description = "Oldest acceptable equipment age in years."
    param_specs = [ParamSpec("max_years", "number", True, "Maximum equipment age (years)")]

    def evaluate(self, ctx: ApplicationContext):
        maximum = self.params["max_years"]
        age = ctx.equipment_age
        if age is None:
            return self._result(
                passed=True,
                applicable=False,
                required=f"{maximum} yrs",
                actual="unknown",
                message="Equipment year not provided; age not evaluated.",
                strength=0.5,
            )
        passed = age <= maximum
        msg = (
            f"Equipment age {age} yrs is within the {maximum}-yr limit."
            if passed
            else f"Maximum equipment age is {maximum} yrs but equipment is {age} yrs old."
        )
        return self._result(
            passed=passed,
            required=f"{maximum} yrs",
            actual=f"{age} yrs",
            message=msg,
            strength=_graded_below(age, maximum, maximum) if passed else 0.0,
        )


@register
class NoPrivatePartyRule(Rule):
    rule_type = "no_private_party"
    label = "No private-party sales"
    description = "Reject private-party (non-dealer) transactions."
    param_specs = []

    def evaluate(self, ctx: ApplicationContext):
        passed = not ctx.is_private_party
        msg = (
            "Dealer transaction (not private party)."
            if passed
            else "Private-party sales are not accepted for this program."
        )
        return self._result(passed=passed, required="dealer sale", actual=(
            "private party" if ctx.is_private_party else "dealer"), message=msg)


# --- Geography / industry filters --------------------------------------------


@register
class ExcludedStatesRule(Rule):
    rule_type = "excluded_states"
    label = "Restricted states"
    description = "States in which the lender will not originate."
    param_specs = [ParamSpec("states", "string[]", True, "Two-letter state codes")]

    def evaluate(self, ctx: ApplicationContext):
        states = [normalize(s) for s in self.params.get("states", [])]
        passed = normalize(ctx.state) not in states
        msg = (
            f"State {ctx.state} is eligible."
            if passed
            else f"Lender does not originate in {ctx.state}."
        )
        return self._result(
            passed=passed,
            required=f"not in {', '.join(s.upper() for s in states)}",
            actual=ctx.state,
            message=msg,
        )


@register
class ExcludedIndustriesRule(Rule):
    rule_type = "excluded_industries"
    label = "Excluded industries / equipment"
    description = "Industries or equipment types the lender will not finance."
    param_specs = [ParamSpec("values", "string[]", True, "Excluded industry/equipment terms")]

    def evaluate(self, ctx: ApplicationContext):
        terms = self.params.get("values", [])
        hits = _contains_any(f"{ctx.industry} {ctx.equipment_type}", terms)
        passed = not hits
        msg = (
            f"Industry/equipment '{ctx.industry}' is not on the exclusion list."
            if passed
            else f"Excluded: {', '.join(hits)} (industry/equipment '{ctx.industry}')."
        )
        return self._result(
            passed=passed, required="not excluded", actual=ctx.industry, message=msg
        )


@register
class RequiresIndustryRule(Rule):
    rule_type = "requires_industry"
    label = "Eligible industry required"
    description = "Restrict a program to specific industries/equipment keywords."
    param_specs = [ParamSpec("keywords", "string[]", True, "Required industry/equipment keywords")]

    def evaluate(self, ctx: ApplicationContext):
        keywords = self.params.get("keywords", [])
        hits = _contains_any(f"{ctx.industry} {ctx.equipment_type}", keywords)
        passed = bool(hits)
        msg = (
            f"Industry '{ctx.industry}' qualifies for this program."
            if passed
            else f"This program is limited to {', '.join(keywords)}; '{ctx.industry}' does not qualify."
        )
        return self._result(
            passed=passed, required=", ".join(keywords), actual=ctx.industry, message=msg
        )


@register
class TruckingFilterRule(Rule):
    rule_type = "trucking_filter"
    label = "Trucking routing"
    description = "Restrict a program to trucking-only or non-trucking deals."
    param_specs = [ParamSpec("mode", "string", True, "'only' or 'exclude'")]

    def evaluate(self, ctx: ApplicationContext):
        mode = normalize(self.params.get("mode", "exclude"))
        if mode == "only":
            passed = ctx.is_trucking
            msg = (
                "Trucking deal — eligible for this trucking program."
                if passed
                else "This program is for trucking deals only."
            )
        else:
            passed = not ctx.is_trucking
            msg = (
                "Non-trucking deal — eligible."
                if passed
                else "Trucking deals are not eligible for this program."
            )
        return self._result(
            passed=passed,
            required=f"trucking={mode}",
            actual="trucking" if ctx.is_trucking else "non-trucking",
            message=msg,
        )


# --- Borrower attributes ------------------------------------------------------


@register
class RequiresUsCitizenRule(Rule):
    rule_type = "requires_us_citizen"
    label = "US citizenship required"
    description = "All guarantors must be US citizens."
    param_specs = []

    def evaluate(self, ctx: ApplicationContext):
        passed = ctx.is_us_citizen
        msg = "Guarantor citizenship requirement met." if passed else (
            "All guarantors must be US citizens.")
        return self._result(passed=passed, required="US citizen", actual=(
            "citizen" if ctx.is_us_citizen else "non-citizen"), message=msg)


@register
class RequiresHomeownerRule(Rule):
    rule_type = "requires_homeowner"
    label = "Homeownership required"
    description = "At least one guarantor must own a home."
    param_specs = []

    def evaluate(self, ctx: ApplicationContext):
        passed = ctx.is_homeowner
        msg = "Homeownership requirement met." if passed else (
            "This program requires guarantor homeownership.")
        return self._result(passed=passed, required="homeowner", actual=(
            "homeowner" if ctx.is_homeowner else "non-homeowner"), message=msg)


@register
class RequiresPhysicalLocationRule(Rule):
    rule_type = "requires_physical_location"
    label = "Physical location required"
    description = "Business must operate from a physical location."
    param_specs = []

    def evaluate(self, ctx: ApplicationContext):
        passed = ctx.has_physical_location
        msg = "Business has a physical location." if passed else (
            "Businesses without a physical location are not eligible.")
        return self._result(passed=passed, required="physical location", actual=(
            "yes" if ctx.has_physical_location else "no"), message=msg)


@register
class RequiresBusinessTypeRule(Rule):
    rule_type = "requires_business_type"
    label = "Business type"
    description = "Restrict to specific legal entity types."
    param_specs = [ParamSpec("types", "string[]", True, "Allowed business types")]

    def evaluate(self, ctx: ApplicationContext):
        allowed = [normalize(t) for t in self.params.get("types", [])]
        passed = normalize(ctx.business_type) in allowed
        msg = (
            f"Business type '{ctx.business_type}' is eligible."
            if passed
            else f"Eligible business types: {', '.join(allowed)}; got '{ctx.business_type}'."
        )
        return self._result(
            passed=passed, required=", ".join(allowed), actual=ctx.business_type, message=msg
        )


# --- Credit history -----------------------------------------------------------


@register
class BankruptcyRule(Rule):
    rule_type = "bankruptcy"
    label = "Bankruptcy"
    description = "Bankruptcy policy: allowed only if discharged long enough ago."
    param_specs = [
        ParamSpec("allowed", "boolean", False, "Whether any past bankruptcy is allowed"),
        ParamSpec(
            "min_years_since_discharge",
            "number",
            False,
            "Minimum years since discharge (if allowed)",
        ),
    ]

    def evaluate(self, ctx: ApplicationContext):
        allowed = self.params.get("allowed", True)
        min_years = self.params.get("min_years_since_discharge")
        if not ctx.has_bankruptcy:
            return self._result(
                passed=True, required="none", actual="none",
                message="No bankruptcy on record.",
            )
        if not allowed:
            return self._result(
                passed=False, required="no bankruptcy", actual="bankruptcy on record",
                message="Any bankruptcy history is disqualifying for this lender.",
            )
        if min_years is not None:
            years = ctx.bankruptcy_discharge_years
            if years is None:
                return self._result(
                    passed=False,
                    required=f"discharged {min_years:g}+ yrs ago",
                    actual="discharge date unknown",
                    message=f"Bankruptcy must be discharged {min_years:g}+ yrs ago; date not provided.",
                )
            passed = years >= min_years
            msg = (
                f"Bankruptcy discharged {years:g} yrs ago (>= {min_years:g})."
                if passed
                else f"Bankruptcy must be discharged {min_years:g}+ yrs ago but it was {years:g} yrs ago."
            )
            return self._result(
                passed=passed,
                required=f"discharged {min_years:g}+ yrs ago",
                actual=f"{years:g} yrs ago",
                message=msg,
            )
        return self._result(
            passed=True, required="discharged", actual="bankruptcy on record",
            message="Past bankruptcy permitted.",
        )


@register
class NoDerogatoryRule(Rule):
    rule_type = "no_derogatory"
    label = "No derogatory credit"
    description = "Reject specified derogatory marks (judgments, liens, etc.)."
    param_specs = [
        ParamSpec(
            "flags",
            "string[]",
            True,
            "Any of: judgments, foreclosures, repossessions, tax_liens, recent_collections",
        )
    ]

    _ATTR = {
        "judgments": ("has_judgments", "open judgments"),
        "foreclosures": ("has_foreclosures", "foreclosures"),
        "repossessions": ("has_repossessions", "repossessions"),
        "tax_liens": ("has_tax_liens", "tax liens"),
        "recent_collections": ("has_recent_collections", "recent collections/charge-offs"),
    }

    def evaluate(self, ctx: ApplicationContext):
        flags = self.params.get("flags", [])
        tripped = []
        checked = []
        for flag in flags:
            attr_label = self._ATTR.get(flag)
            if not attr_label:
                continue
            attr, human = attr_label
            checked.append(human)
            if getattr(ctx, attr, False):
                tripped.append(human)
        passed = not tripped
        msg = (
            f"No disqualifying marks ({', '.join(checked)})."
            if passed
            else f"Disqualifying credit history: {', '.join(tripped)}."
        )
        return self._result(
            passed=passed, required=f"no {', '.join(checked)}",
            actual=", ".join(tripped) or "none", message=msg,
        )


# --- Comparable credit (soft) ------------------------------------------------


@register
class ComparableCreditRule(Rule):
    rule_type = "comparable_credit"
    label = "Comparable borrowing"
    description = "Largest comparable installment credit vs. requested amount."
    param_specs = [ParamSpec("min_pct", "number", True, "Minimum comparable credit %")]

    def evaluate(self, ctx: ApplicationContext):
        minimum = self.params["min_pct"]
        pct = ctx.comparable_credit_pct
        if pct is None:
            return self._result(
                passed=True,
                applicable=False,
                required=f"{minimum:g}%",
                actual="not provided",
                message=f"Comparable borrowing ({minimum:g}% of request) not provided; "
                "subject to manual verification.",
                strength=0.5,
            )
        passed = pct >= minimum
        msg = (
            f"Comparable borrowing {pct:g}% meets the {minimum:g}% guideline."
            if passed
            else f"Comparable borrowing guideline is {minimum:g}% but applicant shows {pct:g}%."
        )
        return self._result(
            passed=passed,
            required=f"{minimum:g}%",
            actual=f"{pct:g}%",
            message=msg,
            strength=_graded_above(pct, minimum, minimum) if passed else 0.0,
        )
