# Strategix AI

**A business-insights dashboard with AI answers, semantic search and a revenue model, shown on a fictional marketing agency.**

[![CI](https://github.com/prerna-m01/Strategix-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/prerna-m01/Strategix-AI/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-teal.svg)](LICENSE)
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/prerna-m01/Strategix-AI)

Strategix AI turns a company's operational data into a dashboard a non-specialist can read: what campaigns cost versus what they earned, how each department is doing year by year, who works where, and which clients matter most. On top of the numbers, a machine-learning model estimates what a new campaign would earn, and Claude answers questions in plain language using only the company's own records and documentation.

The demo client is **Corvane Group**, a fictional London agency. Every name and figure in the dataset is invented.

![Dashboard](docs/screenshots/dashboard.png)

| Campaign results by channel | Revenue estimator |
|---|---|
| ![Campaigns](docs/screenshots/campaigns.png) | ![Revenue estimator](docs/screenshots/revenue-estimator.png) |

![Yearly results](docs/screenshots/yearly-results.png)

---

## What it does

| Feature | How it works |
|---|---|
| **Dashboard** | One branded page with a sticky section menu: summary cards (including "return per $1 spent"), campaign results by channel, yearly department results and trends, people and clients. Plain-language titles and a built-in glossary. |
| **Alerts** (`#/overview`) | Fixed rules flag finished campaigns that lost money, contracts ending within 90 days, yearly results that fell and departments with no employees. Each alert links to the record behind it. |
| **Executive report** (`#/overview`) | **Export report** downloads a Markdown summary: key figures, campaign performance, department results, alerts and rule-based recommendations, computed by the same services as the dashboard. |
| **Company records** (`#/records`) | Search the clients, projects, campaigns, yearly results and departments behind the dashboard. Admins can add and edit all but departments; validation messages from the API appear beside each field. |
| **Revenue estimator** | A gradient-boosting model trained on finished campaigns estimates revenue from budget, channel, project type and client industry, with a likely range. It is scored against a "guess the average" baseline on campaigns it has not seen (R² 0.72 vs −0.01, 51% smaller error on the demo data) and only serves estimates when it beats it. |
| **Ask a question** (`#/knowledge`) | Hybrid search over the documentation and the live business records: a local embedding model (bge-small, no API key) for meaning plus TF-IDF for keywords. Claude writes the answer from the retrieved passages; unrelated questions are refused without calling it. |
| **Get a recommendation** (`#/decision`) | A LangGraph workflow: Claude routes the question to the specialists it needs (finance, marketing, operations, risk, analytics, forecast, knowledge), a strategy step ranks their recommendations, and Claude writes the answer from the findings. |
| **Works without a key** | With no `ANTHROPIC_API_KEY`, routing falls back to keyword rules, answers are quoted lines and recommendations come from templates. |
| **Security** | Sessions in an HttpOnly, SameSite=Strict cookie (no tokens in the browser); bcrypt passwords; tokens signed with PyJWT; only the Admin role can change records, and the public demo login is a read-only "Viewer". Failed logins are rate limited (5 per IP address and email, 30 per IP address, in 15 minutes; then HTTP 429 with `Retry-After`), and AI questions are capped per user (10 a minute, 200 a day). |

## Architecture

```text
Browser ──► FastAPI ─┬─ /api/v1 (JWT in an HttpOnly cookie, or Bearer for scripts)
                     │    ├─ Analytics API ───────► services ─► repositories ─► PostgreSQL
                     │    ├─ Revenue model ───────► scikit-learn (trained on finished campaigns)
                     │    ├─ Ask a question ──────► hybrid search (fastembed + TF-IDF) ─► Claude
                     │    └─ Recommendations ─────► LangGraph: router ─► specialists ─► Claude
                     └─ / (the built React dashboard, same origin)
```

More detail: [docs/architecture.md](docs/architecture.md).

**Stack:** Python 3.11, FastAPI, SQLAlchemy 2, PostgreSQL, Alembic, pandas, scikit-learn, fastembed, LangGraph, Anthropic SDK (Claude Opus 5.5) · React 19, TypeScript, Vite, Tailwind CSS 4, Recharts · pytest, Vitest, GitHub Actions, Docker.

## Run it

### With Docker (one command)

```bash
docker compose up --build
```

Open http://localhost:8000 and sign in as `demo@corvane.example` / `corvane-demo` (a read-only, local-only demo login). The first start creates the database and loads the demo data. To get written answers from Claude, set `ANTHROPIC_API_KEY` in your shell before starting.

### Deploy a live demo (Render)

Click **Deploy to Render** above, or in Render choose **New → Blueprint** and pick this repository. [`render.yaml`](render.yaml) creates the web service and a PostgreSQL database; Render asks for the demo password and, optionally, an Anthropic API key. The first start loads the demo data and creates the read-only demo login `demo@corvane.example`.

On Render's free plan the service sleeps when idle (the first visit then takes a minute) and semantic search is switched off to fit in 512 MB of memory; keyword search and Claude answers still work.

### For development

Prerequisites: Python 3.11+ with [uv](https://docs.astral.sh/uv/), Node.js 20+, PostgreSQL.

```powershell
copy .env.example .env          # then set DATABASE_URL and SECRET_KEY
uv sync
uv run alembic upgrade head
uv run python -m backend.app.etl.orchestrator     # load the demo data
uv run uvicorn backend.app.main:app --reload      # API on :8000
cd frontend; npm install; npm run dev             # dashboard on :5173
```

Regenerate the demo dataset with `uv run python scripts/generate_demo_company.py --write` (deterministic).

## Configuration

| Variable | Purpose |
|---|---|
| `DATABASE_URL`, `SECRET_KEY` | Required. PostgreSQL URL (any `postgres://` form works) and the JWT signing key. |
| `ANTHROPIC_API_KEY` | Optional. Enables Claude (`LLM_MODEL`, default `claude-opus-5-5`; `LLM_EFFORT`, default `medium`). |
| `SEMANTIC_SEARCH_ENABLED` | Meaning-based search with a local model (default on; about 70 MB, downloaded once). |
| `COOKIE_SECURE` | Set `true` anywhere served over https. |
| `LOGIN_MAX_FAILED_ATTEMPTS`, `LOGIN_MAX_FAILED_PER_IP`, `LOGIN_LOCKOUT_WINDOW_SECONDS` | Failed-login limits per IP address and email, per IP address, and the window (defaults 5, 30, 900 seconds). |
| `AI_QUESTIONS_PER_MINUTE`, `AI_QUESTIONS_PER_DAY` | Per-user cap on AI questions (defaults 10 and 200). |
| `DEMO_SEED`, `DEMO_USER_EMAIL`, `DEMO_USER_PASSWORD` | Load the demo data into an empty database and create a read-only demo login at startup. |

All settings are listed in [`.env.example`](.env.example).

## Tests

```powershell
uv run ruff check .                               # backend lint
uv run pytest -q                                  # backend (creates and drops its own PostgreSQL database)
cd frontend; npm run lint; npm test; npm run build
```

CI runs the backend suite against a fresh PostgreSQL, the frontend checks, and a Docker image build on every pull request. Tests never call Claude or download the embedding model; they use fakes.

## Project structure

```text
backend/app/
  api/          FastAPI routers (auth, business data, analytics, ai, ml, system)
  agents/       LangGraph recommendation workflow
  llm/          Claude provider
  rag/          Document loading, chunking, hybrid search, answer writing
  ml/           Campaign revenue model
  etl/          CSV loading, demo preparation
  models/ schemas/ services/ repositories/
frontend/src/   React dashboard (pages, components, charts)
datasets/raw/   Corvane Group demo data (see SOURCES.md)
scripts/        Data generator, smoke check, container start script
```

## Limitations

- **Demo data only.** The dataset is generated; the numbers follow a designed story (growth, a margin dip, losing channels) rather than real business behaviour.
- **Roles are basic.** Admins can change records; every other role can only read, ask and estimate. There are no per-company or per-department permissions.
- **Rate limits are per process.** Login and AI-question counts are kept in memory: they reset on restart and are not shared between instances, which fits the single-instance Render deployment but would need a shared store such as Redis to scale out.
- **No currency conversion.** Every amount is stored with its ISO 4217 currency. Different currencies are shown side by side, never converted or added together, and the revenue model learns from US dollar campaigns only.

## Author

**Prerna Mishra** · [GitHub](https://github.com/prerna-m01) · [LinkedIn](https://linkedin.com/in/prernamishra01)

Licensed under the [MIT License](LICENSE).
