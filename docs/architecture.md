# Strategix AI Architecture

Current-state architecture of the Strategix AI decision intelligence
platform, as implemented in this repository (updated 2026-10-20).

## Components

```text
React + TypeScript dashboard (frontend/, Vite dev server)
        │  relative /api/v1 calls, proxied by Vite to the backend
        ▼
FastAPI application (backend/app/main.py)
        │  JWT bearer authentication on every business/AI route
        ├── Business REST APIs (companies, departments, employees,
        │   clients, projects, campaigns, business KPIs)
        ├── Analytics API (/analytics/*)  -> AnalyticsService -> AnalyticsRepository
        ├── Knowledge assistant (/ai/knowledge/query) -> RAG pipeline
        ├── Decision assistant (/ai/decision/query)   -> LangGraph workflow
        ├── Revenue model status (/ml/campaign-revenue/status) -> ML pipeline
        ├── System status (/system/status)
        └── Health (/health/live, /health/)
        ▼
SQLAlchemy 2.0 ORM  ->  PostgreSQL (schema managed by Alembic)
```

## Backend layers

API routers validate requests with Pydantic schemas and depend on
`get_current_user` for authentication. Services hold business logic,
repositories hold queries, and SQLAlchemy models map the tables:
users, companies, departments, employees, clients, projects, campaigns
and business_kpis.

Errors: domain exceptions map to 404/409/400 responses, request
validation failures return 422, and any unhandled error returns a
generic 500 body while the traceback is written only to the server log.
The health endpoint returns 503 when the database is unreachable;
`/health/live` reports application availability without touching the
database.

## Data ingestion (ETL)

`backend/app/etl/orchestrator.py` loads the case-study CSV files in
`datasets/raw` in dependency order: companies, departments, employees,
clients, projects, campaigns, business KPIs. Each step reads,
validates required columns, transforms types, and loads idempotently
(existing natural keys are skipped, never updated). A failing step
stops the run and reports which step failed and what earlier steps had
already committed. References by company name must be unambiguous;
when several company rows share a name, the load stops rather than
guessing. The system status endpoint performs the same checks
read-only.

An opt-in synthetic demo data set (`backend/app/etl/demo_seed.py`) can
be added and removed explicitly. All of its rows carry a `DEMO-` code
or belong to the clearly named demo company.

## Analytics

Read-only aggregation queries group by surrogate primary keys, use
outer joins where zero counts matter (departments without employees,
clients without projects), and order results deterministically. ROI is
reported as null when a campaign budget is zero. Monetary columns have
no currency in the schema, so the dashboard shows them as plain
numbers.

## Knowledge assistant (RAG)

Project documents are split into overlapping word windows, embedded
with TF-IDF (scikit-learn), and searched by cosine similarity in an
in-memory index rebuilt per request. Matches below a minimum
similarity score produce a `no_context` result instead of an answer.
Answers are extractive: the retrieved passages are returned verbatim
with their source file, chunk index, and similarity score. No language
model is involved.

## Decision assistant (multi-agent workflow)

A fixed LangGraph chain: router, analytics specialist, forecast
specialist, knowledge specialist, synthesis. The router selects
specialists with deterministic keyword rules; unselected specialists
are skipped. Specialists only call existing read-only functions
(AnalyticsService, the ML baseline pipeline, the RAG pipeline), never
generated SQL, and each catches its own failures. The synthesis step
reports `insufficient_evidence` when no specialist found real evidence.
The API response includes per-step execution status and a report that
separates verified facts, retrieved evidence, predictions, and
rule-based recommendations. The default synthesizer is a deterministic
template; an LLM provider can be injected through the `LLMProvider`
interface but none is configured.

## Revenue prediction (ML)

Supervised regression of campaign `revenue_generated` from budget,
campaign type, project type, and company industry. Identifiers,
campaign status, and revenue-derived columns are excluded to prevent
leakage. At least 30 usable rows are required before a train/test
split is attempted; below that the pipeline reports
`insufficient_data` and trains nothing. The model is a mean baseline
(DummyRegressor), evaluated with MAE, RMSE, and R² on held-out rows. No
per-campaign prediction endpoint exists because a mean baseline returns
the same value for every input.

## Frontend

A single-page React application with hash-based routes: Executive
Overview, Business Analytics, Knowledge Assistant, Decision Assistant,
Revenue Prediction, and System & Data Status. Every route requires a
session. The JWT is kept in localStorage, the session ends when the
token expires or the API returns 401, and the sign-in page explains
why. API calls time out (30 seconds by default, 90 seconds for AI
requests). Charts use Recharts with a fixed categorical palette.

## Security notes

Passwords are hashed with bcrypt. Tokens are HS256 JWTs signed with
`SECRET_KEY` from `.env`, which is not committed (`.env.example`
documents the variables). CORS allows only the configured local
origins. Request logs record method, path, and status only. Storing
the token in localStorage is acceptable for local development but
exposes it to any script running on the page; a production deployment
should use secure, HTTP-only cookies, HTTPS, rate limiting on login,
and secrets management.
