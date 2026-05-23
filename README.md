# Lender Matching Platform

A loan underwriting and lender-matching system for equipment finance. It evaluates a
business loan application against multiple lenders' credit policies, determines
eligibility per lender, picks the best-fitting program/tier, explains every decision
criterion-by-criterion, and ranks lenders by a fit score.

The design centers on one idea: **a lender's credit policy is data, not code.** A policy
is a set of programs (tiers), each gated by typed, parameterized rules. Editing a policy
is a data change; adding a new kind of check is a one-class change. This keeps the system
easy to extend as new lender guidelines arrive.

---

## Architecture

```
                       ┌─────────────────────────────────────────────┐
   React + TS UI  ──▶   │  FastAPI REST API                            │
   (Vite, Tailwind)     │   /applications  /lenders  /underwrite  ...  │
                       └───────────────┬─────────────────────────────┘
                                       │
                  ┌────────────────────┼─────────────────────────────┐
                  ▼                    ▼                              ▼
        Underwriting workflow    Matching engine               Rule engine
        validate → derive →      per lender → per program       registry of typed
        match (parallel) →       eligibility + best tier        evaluators; a rule is
        persist                  + fit score + reasons          (rule_type, params)
                  │                                              ▲
                  └──────────────  SQLAlchemy / PostgreSQL  ─────┘
```

### How matching works

1. **Policy model** — `Lender → Program(tier) → Rule`. A rule scoped to a program applies
   only to that program; a rule with no program (`program_id = NULL`) is **lender-wide**
   and applies to every program. A program's effective rule set is `lender-wide + program`.
2. **Rule engine** (`app/rules/`) — every check is a `Rule` subclass registered under a
   `rule_type` (e.g. `min_fico`, `loan_amount_range`, `excluded_industries`,
   `industry_loan_cap`, `trucking_filter`). Each evaluator reads a flat, feature-derived
   `ApplicationContext` and returns a `CriterionResult` that explains itself in plain
   language ("Minimum FICO is 700 but applicant FICO is 650").
3. **Matching engine** (`app/engine/`) — for each lender, evaluates all programs. A program
   is eligible iff its **hard** rules all pass; a lender is eligible iff any program is. It
   reports the best-terms tier the borrower qualifies for, the failing criteria otherwise,
   and a 0-100 fit score (eligible lenders always rank above ineligible ones).
4. **Workflow** (`app/workflow/`) — orchestrates the run as discrete steps: validate
   completeness → derive features → evaluate lenders **in parallel** (each step retried) →
   persist. The step shape maps directly onto a Hatchet workflow (see `DECISIONS.md`).

---

## Tech stack

| Layer        | Choice                                                |
| ------------ | ----------------------------------------------------- |
| Backend      | Python, FastAPI, SQLAlchemy 2.0, Pydantic v2          |
| Database     | PostgreSQL (Docker); SQLite for local dev and tests   |
| Frontend     | React 19 + TypeScript, Vite, Tailwind CSS, React Query|
| Tests        | pytest                                                |

## Repository layout

```
backend/
  app/
    models/       SQLAlchemy models (lenders, programs, rules, applications, results)
    schemas/      Pydantic request/response schemas
    rules/        Rule engine: context (feature derivation), base + registry, evaluators
    engine/       Matching engine + fit scoring
    workflow/     Underwriting orchestration (validate/derive/match/persist) + retry
    seed/         The five lenders, normalized into structured policy data
    api/          REST routers
    crud.py       Persistence helpers
    main.py       App entrypoint (CORS, startup seeding)
  tests/          Evaluators, matcher, workflow, and API tests
frontend/
  src/
    api/          Typed API client + types
    components/   UI primitives + match-results views
    pages/        Applications, New application, Application detail, Lenders, Lender detail
docs/
  lender-guidelines/  Source-document mapping (PDFs themselves are not committed)
docker-compose.yml    Postgres + backend + frontend
```

---

## Quick start

### Option A — Docker (PostgreSQL, one command)

```bash
docker compose up --build
```

- API: <http://localhost:8000> (interactive docs at `/docs`)
- UI: <http://localhost:5173>

The backend creates tables and seeds the five lenders on startup.

### Option B — Local (SQLite, no external services)

**Backend**

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000
```

**Frontend** (in a second terminal)

```bash
cd frontend
npm install
npm run dev                            # http://localhost:5173
```

The dev server proxies `/api` to the backend, so no extra configuration is needed.

### Running the tests

```bash
cd backend && source .venv/bin/activate
pytest
```

---

## API

Full interactive documentation (OpenAPI/Swagger) is served at **`/docs`**. Summary:

| Method   | Path                                          | Description                          |
| -------- | --------------------------------------------- | ------------------------------------ |
| `POST`   | `/api/applications`                           | Create a loan application            |
| `GET`    | `/api/applications`                           | List applications                    |
| `GET`    | `/api/applications/{id}`                       | Get an application (full detail)     |
| `PUT`    | `/api/applications/{id}`                       | Update an application                |
| `DELETE` | `/api/applications/{id}`                       | Delete an application                |
| `POST`   | `/api/applications/{id}/underwrite`            | Run underwriting; returns the result |
| `GET`    | `/api/applications/{id}/runs`                  | List runs for an application         |
| `GET`    | `/api/runs/{run_id}`                           | Get a run with results + reasons     |
| `GET`    | `/api/lenders`                                 | List lenders                         |
| `GET`    | `/api/lenders/{id}`                            | Get a lender with programs + rules   |
| `POST`   | `/api/lenders`                                 | Create a lender                      |
| `PATCH`  | `/api/lenders/{id}`                            | Update a lender                      |
| `POST`   | `/api/lenders/{id}/programs`                   | Add a program (with rules)           |
| `PATCH`  | `/api/lenders/programs/{program_id}`           | Update a program                     |
| `POST`   | `/api/lenders/{id}/rules`                      | Add a rule (lender-wide or program)  |
| `PATCH`  | `/api/lenders/rules/{rule_id}`                 | Edit a rule's params / toggle active |
| `DELETE` | `/api/lenders/rules/{rule_id}`                 | Delete a rule                        |
| `GET`    | `/api/lenders/rule-types`                      | Catalog of rule types + their params |

### Data model

- **Application** (aggregate root) → **Business** (industry, state, years in business,
  revenue), **Guarantor[]** (FICO, credit-history flags), **BusinessCredit** (PayNet,
  TransUnion, comparable credit), **LoanRequest** (amount, term, equipment).
- **Lender** → **Program[]** (tiers) → **Rule[]**; plus lender-wide rules.
- **MatchRun** → **MatchResult[]** (per lender) → **CriterionResult[]** (per rule).

---

## Extending the system

### Adding a new lender (the common case)

A lender is structured data. Build it in the UI (the **Lenders & Policies** screen adds,
edits, toggles and deletes lenders, programs and rules — with a per-parameter editor),
POST the same shape to `/api/lenders` + `/programs` + `/rules`, or add one entry to
`backend/app/seed/lender_data.py`:

```python
{
  "name": "New Lender", "slug": "new-lender",
  "rules": [                      # lender-wide (apply to every program)
    {"rule_type": "excluded_states", "params": {"states": ["CA"]}},
  ],
  "programs": [
    {"name": "Standard", "tier_rank": 1, "rate": "8.00%", "rules": [
      {"rule_type": "min_fico", "params": {"min": 680}},
      {"rule_type": "loan_amount_range", "params": {"min": 10000, "max": 250000}},
    ]},
  ],
}
```

The seed loader validates every `rule_type` against the registry, so typos fail loudly.

### Adding a new kind of check (rule type)

Write one class in `backend/app/rules/evaluators.py` and decorate it with `@register`:

```python
@register
class MinTradeLinesRule(Rule):
    rule_type = "min_trade_lines"
    label = "Minimum trade lines"
    description = "Minimum number of reporting trade lines."
    param_specs = [ParamSpec("min", "number", True, "Minimum trade lines")]

    def evaluate(self, ctx):
        actual = ctx.trade_lines or 0
        passed = actual >= self.params["min"]
        return self._result(passed=passed, required=self.params["min"], actual=actual,
                            message=f"{actual} trade lines vs. {self.params['min']} required.")
```

It is immediately usable in any policy and appears in `/api/lenders/rule-types` for the UI.

---

## Notes

- Source lender PDFs are not committed (they are confidential broker documents); their
  normalized form lives in the seed. See `docs/lender-guidelines/README.md` for the mapping.
- Design rationale, simplifications, and future work are documented in `DECISIONS.md`.
