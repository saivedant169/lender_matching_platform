# Lender Guidelines

The original lender guideline PDFs are **intentionally excluded from version control**
(see `.gitignore`). They are confidential broker documents; only their normalized,
structured form is committed — as seed data in `backend/app/seed/lender_data.py`.

To work with the source documents locally, place the five PDFs in this directory.
The platform maps them as follows:

| Lender                      | Program shape (normalized)                          | Source document                          |
| --------------------------- | --------------------------------------------------- | ---------------------------------------- |
| Stearns Bank                | 3 program families (PayNet / No-PayNet / Corp-only), 3 tiers each | `stearns-bank-ef-credit-box.pdf`         |
| Apex Commercial Capital     | A+ / A / B / C / Medical / Corp-only pricing tiers  | `apex-commercial-broker-guidelines.pdf`  |
| Advantage+ Financing        | Single non-trucking ICP (≤ $75K), startups allowed  | `advantage-plus-broker-icp.pdf`          |
| Citizens Bank               | Tier 1 / Tier 2 / Tier 3, TransUnion-based          | `citizens-bank-2025-ef-program.pdf`      |
| Falcon Equipment Finance    | Single program, A–E rate grid, industry loan caps   | `falcon-ef-rates-programs.pdf`           |

The process for onboarding a **new** lender PDF is documented in the root `README.md`
("Adding a new lender").
