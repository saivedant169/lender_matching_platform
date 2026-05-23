# Design Decisions

## Guiding principle

The assignment emphasizes **extensibility** — easy to edit criteria, easy to add lenders.
Every significant decision optimizes for that. The core bet is a **data-driven rule
engine**: a lender's policy is `Lender → Program(tier) → Rule`, where a rule is a
`(rule_type, params)` pair backed by a registered evaluator. Editing a policy is a data
change; adding a kind of check is a one-class change. No part of the matcher, API, schema,
or UI hard-codes a specific lender.

---

## Which lender requirements were prioritized

All five lenders are modeled from their actual guideline documents. The criteria that drive
real eligibility decisions were prioritized and normalized into rule types:

- **Credit scores** — FICO (`min_fico`), PayNet (`min_paynet`), and TransUnion
  (`min_transunion`). Citizens Bank scores on TransUnion while others use FICO/PayNet; the
  normalized model captures all three independently rather than collapsing them.
- **Time in business / revenue** — `min_time_in_business`, `min_annual_revenue`.
- **Loan sizing** — `loan_amount_range`, plus `industry_loan_cap` for Falcon's
  industry-dependent caps (trucking $150K / commercial $250K / manufacturing $350K).
- **Geography & industry** — `excluded_states`, `excluded_industries` (matches both industry
  and equipment text), `requires_industry` (e.g. Apex medical pricing), and `trucking_filter`
  to route trucking vs. non-trucking deals to the correct program (Falcon, Advantage+).
- **Equipment** — `max_equipment_age`, `no_private_party`.
- **Credit history** — `bankruptcy` (allowed + minimum years since discharge),
  `no_derogatory` (judgments, foreclosures, repossessions, tax liens, recent collections).
- **Borrower attributes** — `requires_us_citizen`, `requires_homeowner`,
  `requires_physical_location`, `requires_business_type` (for corporate-only programs).
- **Down payment / term** — `min_down_payment_pct`, `max_term_months`.
- **Comparable credit** — `comparable_credit`, modeled as a *soft* rule (see below).

Tier structures were modeled faithfully: Stearns Bank's three families (PayNet / No-PayNet /
Corp-only) × three tiers, Apex's A+/A/B/C plus Medical and Corp-only paths, Citizens' three
relationship tiers, Advantage+'s standard vs. start-up paths, and Falcon's standard vs.
trucking programs.

### Fit score

Eligible and ineligible lenders occupy **disjoint score bands** so an eligible lender always
ranks above an ineligible one: eligible in `[60, 100]` (weighted average of how comfortably
each criterion was met), ineligible in `[0, 45]` (proportional to the share of hard rules
passed, so "near misses" rank above hard rejections). The **best program** shown for an
eligible lender is the most-preferred tier the borrower qualifies for (by the lender's own
ordering — best rate first), not merely the one with the widest margin.

---

## Simplifications made (and why)

- **Hatchet not used; orchestration implemented natively.** The workflow is built as
  discrete steps (validate → derive → match → persist) with real fan-out parallelism
  (`asyncio.gather` + `to_thread`) and a retry decorator with backoff. This demonstrates the
  same parallelization/retry semantics the assignment asks for, while avoiding a dependency
  on a running Hatchet engine for a 24-hour build. The step boundaries map 1:1 onto Hatchet
  steps, so porting is mechanical.
- **PDF policies are hand-normalized, not auto-parsed.** Reliable extraction of these
  visually-laid-out, table-heavy PDFs is a project in itself. The valuable, durable artifact
  is the normalized schema and the documented onboarding workflow (README → "Adding a new
  lender"), which is what an ingestion pipeline would ultimately produce.
- **Comparable-credit and a few qualitative checks are soft rules.** "Comparable installment
  credit ≥ X% of request" depends on data a broker confirms manually; modeling it as a soft
  rule lets it influence the fit score and surface in the UI without hard-rejecting realistic
  applications that simply omit the figure.
- **Some fleet/operational sub-rules are out of scope.** Falcon's "operating 5+ trucks" and
  "A/B credits only", and Stearns' revolver-utilization thresholds, aren't represented as
  rules because the data model doesn't capture fleet size or revolving balances at that
  granularity. They're natural future rule types (the engine already supports adding them).
- **Guarantors are aggregated conservatively.** Multiple guarantors are supported; matching
  uses the minimum FICO and ORs derogatory flags (worst-case underwriting).
- **Schema bootstrap via `create_all` + idempotent seeding** rather than Alembic migrations,
  appropriate for the timeframe. Money is stored as floating point for arithmetic simplicity.
- **No authentication.** Out of scope for the assignment; the API is open in this build.

---

## What I would add with more time

- **Hatchet integration** — wire the existing step functions into a real Hatchet workflow
  with durable retries and observability.
- **Async/background runs** — return `202 Accepted` with a run id and poll status, instead of
  running underwriting synchronously in the request (the status field and run states already
  support this).
- **Bulk policy tooling** — cloning a program/tier, reordering rules by drag, and
  importing a whole policy from a pasted spec. (The UI already supports adding, editing,
  toggling and deleting lenders, programs and rules individually, with a structured,
  per-parameter editor generated from `/api/lenders/rule-types`.)
- **Richer data model** — fleet size, revolving/unsecured debt thresholds, multi-guarantor
  detail, and the additional rule types those unlock.
- **Alembic migrations**, decimal money types, audit history of policy edits, and
  authentication/authorization.
- **A PDF-assisted onboarding tool** — extract candidate criteria from a new guideline PDF
  and pre-fill the policy form for human review.
