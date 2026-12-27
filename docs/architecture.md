# Strategix AI Architecture

How the system is built, as implemented in this repository (updated December 2026).

## Components

```text
Browser (React dashboard, same origin as the API)
        │  /api/v1 — session in an HttpOnly cookie (or Bearer for scripts)
        ▼
FastAPI application (backend/app/main.py)
        ├── Business REST APIs (companies, departments, employees, clients,
        │   projects, campaigns, KPIs)
        ├── Analytics API (/analytics/*) -> AnalyticsService -> AnalyticsRepository
        ├── Revenue model (/ml/campaign-revenue/status, /estimate)
        ├── Knowledge assistant (/ai/knowledge/query) -> hybrid search -> Claude
        ├── Decision assistant (/ai/decision/query) -> LangGraph workflow -> Claude
        ├── System status (/system/status), health (/health/live, /health/)
        └── The built dashboard at "/" when FRONTEND_DIST is set (Docker)
        ▼
SQLAlchemy 2.0 ORM -> PostgreSQL (schema managed by Alembic)
```

## Backend layers

Routers validate requests with Pydantic schemas and depend on `get_current_user`. Services hold business logic, repositories hold queries, and SQLAlchemy models map the tables (users, companies, departments, employees, clients, projects, campaigns, business_kpis).

Errors: domain exceptions map to 404/409/400, validation failures return 422, and unhandled errors return a generic 500 while the traceback is logged server-side only. `/health/` returns 503 when the database is unreachable; `/health/live` reports only that the app is up.

## Data

`scripts/generate_demo_company.py` writes the fictional Corvane Group dataset to `datasets/raw/*.csv` (420 employees, 40 clients, 147 projects, 729 campaigns, 115 yearly KPIs, all USD, deterministic). `backend/app/etl/orchestrator.py` loads the files in dependency order; each step validates columns, transforms types and loads idempotently (existing natural keys are skipped). Ambiguous company or department names stop the load rather than guessing.

Clients, projects, campaigns and employees each store the ISO 4217 `currency` of their amounts (default USD, `backend/app/core/currency.py`). Nothing converts between currencies: totals are kept per currency, and a client whose projects use several currencies has no single total.

`backend/app/etl/prepare_demo.py` runs at container start when `DEMO_SEED=true`: it loads the CSVs into an empty database and creates a read-only demo login.

## Analytics

Read-only aggregation queries group by primary keys, use outer joins where zero counts matter and order results deterministically. ROI is null when a budget is zero. The dashboard totals campaigns per channel and computes "return per $1 spent" from finished campaigns only, since running ones have not earned their full revenue.

### Editing records

`PUT /clients|projects|campaigns|business-kpis/{id}` replaces a record and applies the same checks as creating one: field types and limits in `schemas/fields.py`, then unique codes (409) and existing references (422, in the shape of FastAPI's own errors). The Company records page draws its lists and forms from one description per kind of record, `frontend/src/lib/records.ts`.

### Alerts

`GET /analytics/alerts` (`services/alert_service.py`) applies four fixed rules to the current records: finished campaigns with a negative ROI, contracts ending within 90 days, KPIs below the previous year, and departments with no employees. Each alert is a risk or an opportunity (a contract to renew), has a severity, and names the record behind it, which the Overview page links to on the Company records page (`#/records?type=…&id=…`).

### Executive report

`GET /analytics/executive-report` (`services/executive_report.py`) returns the Overview page as a Markdown file. Its totals come from `services/campaign_metrics.py`, which follows the same rules as the dashboard's `lib/campaigns.ts`, and its next steps from the fixed rules in `services/recommendations.py`.

## Revenue model (ML)

Predicts a campaign's revenue from budget, channel (`campaign_type`), `project_type` and the client's industry, learning only from finished campaigns in US dollars. The model is a `GradientBoostingRegressor` on a log scale (`TransformedTargetRegressor`), scored on a held-out split next to a mean baseline (`DummyRegressor`). Estimates are served only when the model's MAE beats the baseline's; on the demo data R² is 0.72 versus −0.01. The estimate endpoint returns a likely range from the held-out actual/estimate ratios (10th to 90th percentile). The trained model is cached until the finished-campaign data changes.

## Knowledge assistant (RAG)

Documents (README, this file, dataset notes, module READMEs) and a document generated from the live business records are split by markdown section into passages. Each passage is indexed twice:

- **Meaning:** a local embedding model (`BAAI/bge-small-en-v1.5` via fastembed, ONNX, no API key), vectors cached per passage.
- **Keywords:** TF-IDF with light stemming and two-word phrases.

Ranking is 75% meaning, 25% keywords. A passage with strong meaning similarity counts as relevant even without shared words; otherwise a keyword-coverage check applies, so unrelated questions return `no_context`. With an Anthropic API key, Claude writes the answer from the top passages; without one, or if the call fails, the best-matching lines are quoted. The knowledge base is built in the background at startup.

## Decision assistant (multi-agent workflow)

A LangGraph chain: router → analytics → forecast → knowledge → finance → marketing → operations → risk → strategy → synthesis. Only the specialists a question needs do any work.

- **Router:** Claude picks the specialists with structured output limited to the known names; keyword rules are the fallback, and a question that matches none goes to the knowledge search, which can tell it has no answer.
- **Specialists:** call existing read-only functions only (AnalyticsService, the revenue model, the knowledge pipeline with business records); each catches its own failures.
- **Domain specialists** (`agents/domain.py`): finance, marketing, operations and risk each report facts and rule-based recommendations from AnalyticsService, AlertService and client contracts.
- **Strategy step:** ranks those recommendations by priority. A strategy question runs all four domain specialists first.
- **Synthesis:** Claude writes a direct answer, supporting facts and next steps from a digest of the findings (totals, return per channel, best and worst campaigns, latest department results). With no evidence it reports `insufficient_evidence` and Claude is not called. Without a key, a deterministic template is used.

The response also carries per-step status and a report separating verified facts, retrieved evidence, predictions and rule-based recommendations.

## Claude integration

`backend/app/llm/claude.py` implements the `LLMProvider` interface on the Anthropic SDK: model `claude-opus-5-5` (configurable), effort `medium`, server-side refusal fallback, structured outputs for routing. Every failure (API error, refusal, truncation) raises `LLMError`, and every caller falls back to its deterministic behaviour. Tests use a fake client.

## Frontend

A React single-page app with hash routes. A sticky sidebar menu lists the dashboard (with its sections: summary, campaigns, yearly results, people, clients when it is open) and every other page, grouped as "Smart tools" (ask a question, get a recommendation, revenue forecast) and "More" (overview, company records, system health). Brand name and colours come from `frontend/src/lib/brand.ts` and the `@theme` palette in `index.css`; the chart palette is checked for colour-blind separation.

## Security

- Passwords hashed with bcrypt; tokens are HS256 JWTs signed with `SECRET_KEY`.
- The browser session is an HttpOnly, SameSite=Strict cookie scoped to `/api` (Secure when `COOKIE_SECURE=true`); the app never stores a token in page-readable storage. API clients may send a Bearer header instead.
- Only the `Admin` role may create, change or delete records. Every other role, including `Viewer` (the public demo login), may read, ask and estimate. The check is part of `get_current_user`, so new write endpoints are admin-only by default.
- CORS allows only configured origins; request logs record method, path and status only.
- Not yet done: finer-grained permissions than Admin and read-only, secrets management beyond environment variables.

## Deployment

A multi-stage `Dockerfile` builds the dashboard and serves it from the API, bakes in the embedding model and runs as an unprivileged user. `scripts/start.sh` migrates, prepares the demo and starts uvicorn. `docker-compose.yml` runs the app with PostgreSQL locally; `render.yaml` deploys a web service and database on Render. CI (GitHub Actions) runs the backend tests against PostgreSQL, the frontend checks, and a Docker build.
