# Campaign Revenue Model

## Current model (December 2026)

- **Task:** estimate a campaign's revenue from what is known when it is planned: budget, channel (`campaign_type`), `project_type` and the client's industry.
- **Training data:** finished campaigns only (`status = completed`); planned, running and paused campaigns have not earned their full revenue yet.
- **Model:** `GradientBoostingRegressor` on a log scale (`TransformedTargetRegressor` with `log1p`/`expm1`), in `revenue_model.py`.
- **Check against a baseline:** the same held-out split is scored for the model and for a mean baseline (`DummyRegressor`). Estimates are only served when the model's MAE beats the baseline's.
- **Result on the Corvane demo data:** trained on 527 campaigns, tested on 132 unseen ones: R² 0.72 and MAE about $178k, versus R² −0.01 and MAE about $361k for the mean baseline (51% smaller error). Budget drives most decisions (about 84%), then channel (about 12%).
- **Serving:** `GET /api/v1/ml/campaign-revenue/status` (accuracy, baseline, drivers, valid inputs) and `POST /api/v1/ml/campaign-revenue/estimate` (estimate plus a likely range: the middle 80% of held-out actual/estimate ratios). The trained model is cached until the finished-campaign data changes.

The notes below are the original phase-1 use-case evaluation, kept for history.

---

## ML Phase 1 — Use-Case Evaluation & Data-Preparation Pipeline

This documents the ML use-case selection required before writing any
model code, per the current schema and actual data volume (checked
2026-09-08).

## Actual data volume (checked against the live database and the
synthetic source CSVs — not assumed)

| Entity | Rows in `datasets/raw/*.csv` | Rows currently in PostgreSQL |
|---|---|---|
| companies | 1 | 6 (4 are pre-existing duplicate "Publicis Groupe" rows, not from any ETL load) |
| departments | 8 | 2 (pre-existing stray rows, not from any ETL load) |
| employees | 4 | 0 |
| clients | 2 | 0 |
| projects | 2 | 0 |
| campaigns | 2 | 0 |
| business_kpis | 3 | 1 (pre-existing stray row) |

This is a small synthetic case-study dataset, not production data.
**2 projects and 2 campaigns are nowhere near enough to train a
meaningful model of any kind**, and the live database currently has
**zero** permanently-loaded projects/campaigns/clients at all (every
prior ETL phase verified loading against real data, then cleaned its
own temp rows back out — see the ETL phase reports). This fact alone
determines the shape of this phase: build the pipeline, don't fake a
trained model.

## Candidate use cases considered

### 1. Project budget prediction — plausible, not selected
Target: `Project.budget`. Features: `project_type`, client industry,
company industry, start-date-derived features. Structurally supported
(all columns exist, no invented labels), but only 2 project rows
exist in the whole synthetic dataset. Deprioritized in favor of
Campaign Revenue Prediction below, which has a cleaner
feature/target temporal story (budget is genuinely known before a
campaign runs; revenue is only known after).

### 2. Campaign revenue prediction — **selected**
Target: `Campaign.revenue_generated`. Features known at campaign
launch: `budget`, `campaign_type`, joined `project_type`, joined
`company.industry`. See "Selected use case" below.

### 3. Project/campaign risk classification — rejected
No `risk` label exists anywhere in the schema. A binary label could
be *derived* (e.g. `net_return < 0`), but choosing that threshold is
a business-rule decision this project's own conventions require
stopping to ask about (see e.g. the Business KPI ETL dedup-key
decision), and doing so on 2 campaigns would produce a meaningless
classifier regardless. Rejected for this phase.

### 4. Employee/project workload analysis — rejected (schema gap, not
just volume)
`Employee` links only to `Department` (`Employee.department_id`).
There is **no relationship at all** between `Employee` and
`Project`/`Campaign` anywhere in the schema — no join path exists.
This isn't a data-volume problem, it's a missing relationship; this
use case cannot be built without a schema change, which is out of
scope for this phase.

### 5. Client/project outcome prediction — rejected
No explicit "outcome" (success/failure) label exists. `Project.status`
is a free-text column with whatever values happen to be loaded (2
rows: "active", "planned" in the current CSV) — not an enumerated,
well-populated classification target. Rejected for the same reason as
budget prediction: even less feature/target structure than campaign
revenue, and far too few rows either way.

## Selected use case: Campaign Revenue Prediction

- **ML problem type:** supervised regression.
- **Target variable:** `Campaign.revenue_generated` (Numeric).
- **Features (known at campaign launch, before revenue exists):**
  - `budget` (`Campaign.budget`, numeric)
  - `campaign_type` (`Campaign.campaign_type`, categorical, one-hot)
  - `project_type` (`Project.project_type`, categorical, one-hot)
  - `company_industry` (`Company.industry`, categorical, one-hot)
- **Source tables:** `campaigns`, `projects`, `companies`.
- **Joins required:** `campaigns.project_id -> projects.id`,
  `projects.company_id -> companies.id` (the same FK relationships
  already established by the ETL/analytics layers — this pipeline
  does not invent any new relationship).
- **Explicitly excluded from features** (see
  `backend/app/ml/config.py::EXCLUDED_COLUMNS` and the leakage-guard
  assertion in `dataset.py`):
  - `net_return`, `roi_percent` — both are arithmetically derived
    *from* `revenue_generated`; including them would let the model
    trivially reconstruct the answer.
  - `status` — a campaign's lifecycle stage is entangled with whether
    revenue has been realized yet (e.g. a `"planned"` campaign in the
    current data has `revenue_generated = 0` simply because it hasn't
    run). Including it would leak temporal information.
  - All identifiers (`campaign_id`, `project_id`, `company_id`,
    `*_name`/`*_code`) — no predictive meaning, and `company_name` in
    particular is not even unique in this database (4 rows literally
    named "Publicis Groupe").
- **Minimum data requirements:**
  - `MIN_TRAINING_ROWS = 30` — the floor below which attempting a
    train/test split is mechanically pointless.
  - `RECOMMENDED_PRODUCTION_ROWS = 200` — a realistic floor for a
    baseline that could actually inform a business decision, spread
    across varied campaign/project types and industries so the model
    isn't just memorizing a handful of points.
- **Is the current dataset sufficient? No.** 2 campaign rows exist in
  the synthetic CSV; 0 exist permanently in the database. This is
  roughly **15x below** the mechanical minimum and **100x below** the
  recommended production floor.

## What was built instead of a trained model

Per the instruction to build the pipeline rather than fabricate
metrics from insufficient data:

- `features.py` — read-only extraction of the joined
  campaign/project/company dataset via the existing SQLAlchemy
  models (no dependency on `AnalyticsRepository`/`AnalyticsService`
  or any ETL loader — fully separated, per project convention).
- `dataset.py` — feature/target construction: null-row dropping
  (documented, not imputed — there's no sound way to guess a missing
  budget or revenue figure), one-hot encoding, and an explicit
  leakage-guard assertion that fails loudly if any excluded column
  ends up in the feature matrix. `split_dataset` refuses to split a
  dataset below `MIN_TRAINING_ROWS`, raising `InsufficientDataError`
  with the real row count rather than returning a near-empty split.
- `baseline_model.py` — a `DummyRegressor(strategy="mean")` baseline
  (the standard "smallest defensible baseline" for regression: always
  predict the training-set mean, ignoring every feature) plus
  MAE/RMSE/R² evaluation. This code is real and tested against
  synthetic *test* fixtures (enough rows to exercise it mechanically)
  — that is a test of the code's correctness, not a claim about a
  production model.
- `pipeline.py::run_campaign_revenue_baseline(db)` — the real
  entrypoint. Run against the live database, it correctly reports
  `status="insufficient_data"` with the true row count rather than
  training or reporting any metric. See the final report for its
  actual output against the live database.

## Known limitations

1. The dataset is 15x-100x too small for any credible model, by
   design of the underlying synthetic case study.
2. Even at full CSV volume (2 rows), campaign_type/project_type/
   company_industry each have at most 2 distinct values — one-hot
   encoding such low-cardinality categoricals on so few rows would
   produce a feature matrix wider than it is tall.
3. No date-derived features (campaign duration, seasonality) are
   included in this baseline; `end_date` is null for
   not-yet-finished campaigns, which is itself entangled with the
   target for the same reason `status` was excluded — properly
   handling this needs more data and is left for a future iteration.
4. This baseline only covers Campaign Revenue Prediction. The other
   four candidate use cases remain unbuilt (three rejected outright
   for this phase, one — project budget prediction — plausible but
   deprioritized).
