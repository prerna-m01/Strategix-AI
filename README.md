# 🚀 Strategix AI

> **AI Executive Decision Intelligence Platform**
> **Demo client:** Corvane Group, a fictional marketing & communications agency

🚧 **Project Status: Under Active Development**. See [Status](#-status) and [Running Locally](#️-running-locally).

Strategix AI is an enterprise-focused AI platform being developed to demonstrate how **Business Intelligence, Machine Learning, Retrieval-Augmented Generation (RAG), and Multi-Agent AI** can be combined to support executive-level business decision-making.

The platform is being built incrementally, beginning with a modular backend and enterprise business data layer before progressing toward analytics, machine learning, AI agents, RAG, dashboards, and deployment.

All business data is fictional: Corvane Group, its people, clients and figures are invented for demonstration.

---

# 📌 Overview

Strategix AI aims to transform enterprise business data into actionable intelligence.

The long-term platform will allow executives to:

* Monitor business KPIs
* Analyze companies, employees, clients, projects, and campaigns
* Identify business risks
* Detect opportunities
* Forecast business performance
* Query organizational knowledge
* Receive AI-generated strategic recommendations
* Interact with specialized AI agents

The current implementation provides the enterprise backend and business data layer, an executive analytics dashboard, a documentation knowledge assistant, and a multi-agent decision workflow. Each one reports honestly when the data or evidence is insufficient.

---

# 🎯 Problem Statement

Large organizations generate data across multiple business functions including:

* Finance
* Marketing
* Operations
* Human Resources
* Client Management
* Projects
* Campaigns

Traditional reporting systems primarily present information through dashboards and reports.

Executives still need to manually connect information across different business areas to understand:

* What is happening?
* Why is it happening?
* What risks exist?
* Where are opportunities?
* What should happen next?

Strategix AI is designed to eventually provide an intelligent layer over this business data.

---

# 💡 Vision

The long-term vision is to build an **Executive Decision Intelligence Platform** capable of combining structured enterprise data with AI reasoning.

The intended flow is:

```text
Enterprise Data
       │
       ▼
Data & Business Intelligence Layer
       │
       ▼
Analytics + Machine Learning
       │
       ▼
Knowledge Retrieval (RAG)
       │
       ▼
Specialized AI Agents
       │
       ▼
Executive Strategy Agent
       │
       ▼
Strategic Recommendations
```

The project is intentionally being developed in stages so that the AI layer is built on top of a reliable enterprise data and software architecture.

---

# 🏗️ Current Architecture

```text
                React + TypeScript dashboard (frontend/)
                            │  /api/v1 via the Vite dev proxy
                            ▼
                     FastAPI application
                            │  JWT bearer auth on every business & AI route
     ┌──────────────┬───────┴───────┬───────────────┬──────────────┐
     ▼              ▼               ▼               ▼              ▼
 Business APIs  Analytics API  Knowledge assistant  Decision      Revenue model
 (CRUD)         (BI aggregates) (RAG, TF-IDF,       assistant     status (ML
                                extractive answers) (LangGraph)   baseline)
     │              │               │               │              │
     └──────────────┴───── Service / Repository layers ────────────┘
                            │
                     SQLAlchemy 2.0 ORM
                            │
                PostgreSQL (schema managed by Alembic)
```

A fuller description of each component, including the ETL pipeline,
the multi-agent graph, and the security model, is in
[`docs/architecture.md`](docs/architecture.md).

---

# ✨ Planned Capabilities

## Executive Intelligence

* Executive decision support
* Strategic recommendations
* Cross-functional analysis
* KPI monitoring
* Risk detection
* Opportunity identification
* Executive reporting

## Business Intelligence

* Revenue analytics
* Marketing analytics
* Client intelligence
* Project analytics
* Campaign performance
* Workforce analytics
* Department performance
* Financial analytics

## Artificial Intelligence

* Multi-Agent AI
* LangGraph workflows
* Retrieval-Augmented Generation
* Business knowledge retrieval
* AI reasoning
* Executive summarization
* Strategic planning assistance

## Machine Learning

Planned capabilities include:

* Revenue forecasting
* Customer segmentation
* Campaign prediction
* Risk prediction
* Trend forecasting
* Time-series analysis

---

# 🧩 Current Business Domain Model

The current backend is being developed around the following business entities:

```text
Company
   │
   ├── Departments
   ├── Employees
   ├── Clients
   │      │
   │      └── Projects
   │             │
   │             └── Campaigns
   │
   └── Business KPIs
```

Current core entities include:

| Entity       | Purpose                                  |
| ------------ | ---------------------------------------- |
| User         | Authentication and authorization         |
| Company      | Enterprise/company information           |
| Department   | Organizational departments               |
| Employee     | Workforce information                    |
| Client       | Client/business relationship information |
| Project      | Client/company project information       |
| Campaign     | Marketing/campaign information           |
| Business KPI | Business performance metrics             |

---

# 🛠️ Technology Stack

## Implemented

* **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2.0, PostgreSQL (psycopg v3), Alembic, Pydantic Settings, Uvicorn
* **Auth:** JWT (python-jose), bcrypt password hashing (passlib)
* **Data & ML:** pandas, scikit-learn (TF-IDF retrieval, baseline regression)
* **Agents:** LangGraph (fixed, read-only specialist workflow)
* **Frontend:** React 19, TypeScript, Vite, Tailwind CSS 4, Recharts
* **Testing:** pytest + FastAPI TestClient, Vitest + Testing Library

## Planned (not installed)

* An LLM provider for abstractive answers (the code has an `LLMProvider` seam; nothing is configured)
* A semantic embedding model / vector database for retrieval
* Power BI reports, Docker, cloud deployment, CI

---

# 📂 Project Structure

```text
Strategix-AI/
├── backend/
│   ├── app/
│   │   ├── api/          # Routers: auth, business entities, analytics, ai, ml, system, health
│   │   ├── agents/       # LangGraph decision workflow (router, specialists, synthesis, report)
│   │   ├── auth/         # JWT, hashing, current-user dependency
│   │   ├── config/       # Pydantic settings (reads .env)
│   │   ├── core/         # Exceptions, handlers, logging
│   │   ├── database/     # Engine, session, declarative base
│   │   ├── etl/          # CSV ETL pipeline, orchestrator, opt-in demo data
│   │   ├── ml/           # Campaign-revenue baseline pipeline
│   │   ├── models/       # SQLAlchemy models
│   │   ├── rag/          # Document loading, chunking, TF-IDF retrieval, extractive answers
│   │   ├── repositories/ # Queries
│   │   ├── schemas/      # Request/response models
│   │   ├── services/     # Business logic
│   │   └── main.py
│   └── alembic/versions/ # Migrations
├── frontend/             # React dashboard (src/pages, src/components, src/api)
├── datasets/raw/         # Synthetic case-study CSVs + SOURCES.md
├── docs/architecture.md
├── scripts/smoke_check.py
├── tests/                # Backend tests
├── .env.example
└── pyproject.toml
```

---

# 🔄 Status

| Area | Status |
| --- | --- |
| Backend foundation, business entities, auth | ✅ Implemented |
| ETL for all seven datasets | ✅ Implemented |
| Analytics API (9 endpoints) | ✅ Implemented |
| Client dashboard (one page, branded) | ✅ Implemented |
| Knowledge assistant (RAG, extractive) | ✅ Implemented |
| Decision assistant (LangGraph multi-agent) | ✅ Implemented, template synthesis (no LLM) |
| Campaign revenue model | ⚠️ Trains on 729 campaigns; still a mean baseline |
| LLM provider, deployment | ⏳ Planned |

---

# ⚙️ Running Locally

## Prerequisites

* Python 3.11+ and [uv](https://docs.astral.sh/uv/)
* Node.js 20+ and npm
* PostgreSQL with a database for the app (e.g. `strategix_ai`)

## 1. Configure the environment

```powershell
cd C:\Strategix-AI
copy .env.example .env      # then edit DATABASE_URL and SECRET_KEY
uv sync
cd frontend
npm install
```

`.env` must sit in the repository root: the backend reads it from the
current working directory. It is git-ignored; never commit it.

## 2. Create or upgrade the database schema

```powershell
cd C:\Strategix-AI
uv run alembic upgrade head
uv run alembic check          # "No new upgrade operations detected."
```

## 3. Start the backend (terminal 1, from the repository root)

```powershell
cd C:\Strategix-AI
uv run uvicorn backend.app.main:app --reload
```

* API: http://127.0.0.1:8000/api/v1
* OpenAPI docs: http://127.0.0.1:8000/docs

## 4. Start the frontend (terminal 2)

```powershell
cd C:\Strategix-AI\frontend
npm run dev
```

Open the **Local** URL that Vite prints, normally http://localhost:5173/.
If 5173 is busy, Vite picks the next free port (5174, ...). The dev server
proxies `/api` to `http://127.0.0.1:8000`. To point it elsewhere, set
`STRATEGIX_BACKEND_URL` (environment or `frontend/.env.local`). No source
edits are needed.

## 5. Sign in

Sign in with an existing user account from the `users` table. Local
test credentials live in your git-ignored `.env`
(`STRATEGIX_SMOKE_EMAIL` / `STRATEGIX_SMOKE_PASSWORD`); no password is
stored in this repository. Tokens expire after `ACCESS_TOKEN_EXPIRE_MINUTES`, after which the app
returns to the sign-in page and says the session expired.

## 6. Loading data (optional, explicit)

Nothing is seeded automatically.

```powershell
# (Re)generate the Corvane Group dataset in datasets/raw (deterministic)
uv run python scripts/generate_demo_company.py --write

# Load datasets/raw/*.csv (idempotent; stops with a clear message on a problem)
uv run python -m backend.app.etl.orchestrator

# OR add clearly labelled synthetic demo data (dry run first, then --apply)
uv run python -m backend.app.etl.demo_seed
uv run python -m backend.app.etl.demo_seed --apply
uv run python -m backend.app.etl.demo_seed --remove   # deletes only demo rows
```

Demo rows use `DEMO-` codes and the company
"Strategix Demo Co (synthetic demo data)". The System & Data Status page
counts them separately. The demo set deliberately has fewer campaigns
than the ML minimum, so it never makes the revenue model look trained.

---

# 🖥️ Using the Application

The menu shows one page, the **Dashboard**: summary cards, campaign
results by channel, yearly department results and trends, people, and
clients and projects. The sidebar jumps between those sections. The
pages below still work at their address but are not in the menu.

| Page | What it does | Data source |
| --- | --- | --- |
| Dashboard (`#/`) | Everything above, in plain language, amounts in US dollars | Analytics API |
| Overview (`#/overview`) | Earlier one-page summary | Analytics API |
| Knowledge Assistant | Ask about the project documentation; returns cited passages verbatim or says nothing relevant was found | `POST /api/v1/ai/knowledge/query` |
| Decision Assistant | Routes a question to analytics / forecast / knowledge specialists and shows each step, facts, evidence, predictions and rule-based recommendations | `POST /api/v1/ai/decision/query` |
| Revenue Prediction | Model status, data requirement progress, real metrics only if trained | `GET /api/v1/ml/campaign-revenue/status` |
| System & Data Status | DB connectivity, schema revision, row counts, demo rows, ETL readiness, feature availability | `GET /api/v1/system/status` |

No external API key is needed for any feature.

---

# 🧪 Testing and Checks

```powershell
cd C:\Strategix-AI
uv run pytest -q                 # backend suite
uv run alembic check

cd frontend
npm test                         # Vitest
npm run lint                     # oxlint
npx tsc -b                       # type check
npm run build                    # production build
```

Backend tests that touch PostgreSQL create uniquely named fixture rows
and delete only those rows. Newer API, analytics and demo-data tests use
an isolated in-memory SQLite database (`tests/conftest.py`).

### Smoke check against a running backend

```powershell
$env:STRATEGIX_SMOKE_EMAIL = "dev@strategix.local"
$env:STRATEGIX_SMOKE_PASSWORD = "<password>"
uv run python scripts/smoke_check.py
```

It is read-only and never prints tokens. Without the two variables it
runs only the unauthenticated checks.

---

# 🩺 Troubleshooting

| Symptom | Likely cause / fix |
| --- | --- |
| `ValidationError: 2 validation errors for Settings ... Field required` on startup | The backend was not started from the repository root, so `.env` was not found. `cd C:\Strategix-AI` first. |
| Sign-in page says "Unable to reach the Strategix AI backend" | Backend not running on port 8000, or `STRATEGIX_BACKEND_URL` points elsewhere. Check http://127.0.0.1:8000/api/v1/health/live. |
| `/api/v1/health/` returns 503 | Application is up but PostgreSQL is unreachable. Check the service and `DATABASE_URL`. |
| Vite opened on 5174 instead of 5173 | Port 5173 was busy. Use the URL Vite prints; the proxy works on any port. |
| Calling the API directly from another origin fails with CORS errors | Add that origin to `CORS_ORIGINS` in `.env`. The Vite proxy does not need CORS. |
| Dashboard mostly zeros/empty | The database has little business data. See System & Data Status for what is loaded and what blocks the ETL. |
| `npm test` fails with "Timeout waiting for worker" | Machine under heavy load (e.g. tests run in parallel with a build). Re-run on its own. |

---

# ⚠️ Known Limitations

* **Revenue model is a baseline.** It trains on the 729 demo campaigns
  but always predicts the average, so no per-campaign prediction is
  offered.
* **No LLM.** Knowledge answers are extractive quotes and decision
  answers are deterministic templates. Routing is keyword-based and
  retrieval is lexical (TF-IDF) over a small documentation corpus. The
  assistants do not "know" the whole business.
* **Currency is assumed.** The schema stores no currency; the demo
  data is all in US dollars and the dashboard shows it that way.
* **Local-development security only.** The JWT is kept in
  localStorage, there is no login rate limiting or refresh token, and
  `DEBUG`/CORS defaults target localhost. Use a strong `SECRET_KEY` (at
  least 32 random bytes). This is not a production deployment.

---

# 🗄️ Database Architecture

Strategix AI uses PostgreSQL as its primary relational database.

SQLAlchemy provides the ORM layer while Alembic manages database schema versioning.

```text
FastAPI
   │
   ▼
Service Layer
   │
   ▼
Repository Layer
   │
   ▼
SQLAlchemy
   │
   ▼
PostgreSQL
   │
   ▲
   │
Alembic Migrations
```

Current database entities include:

```text
users
companies
departments
employees
business_kpis
clients
projects
campaigns
```

---

# 🧱 Engineering Architecture

Strategix AI follows a layered backend architecture.

```text
API Layer
    │
    ▼
Schema / Validation Layer
    │
    ▼
Service Layer
    │
    ▼
Repository Layer
    │
    ▼
SQLAlchemy Models
    │
    ▼
PostgreSQL
```

### API Layer

Responsible for:

* HTTP endpoints
* Authentication dependencies
* Request handling
* Response serialization

### Schema Layer

Responsible for:

* Request validation
* Response validation
* Data contracts

### Service Layer

Responsible for:

* Business logic
* Workflow coordination
* Business rules

### Repository Layer

Responsible for:

* Database queries
* CRUD operations
* Persistence

### Model Layer

Responsible for:

* Database tables
* Relationships
* Constraints

---

# 🧠 AI Architecture

The implemented multi-agent workflow (see `backend/app/agents/README.md`):

| Node | Responsibility | Backed by |
| --- | --- | --- |
| Router | Picks the relevant specialists with deterministic keyword rules | `agents/router.py` |
| Analytics specialist | Campaign performance and latest department KPIs | `AnalyticsService` (read-only) |
| Forecast specialist | Whether a revenue baseline can be trained, and its metrics if so | ML baseline pipeline |
| Knowledge specialist | Cited passages from the project documentation | RAG pipeline |
| Synthesis | Combines real specialist output; returns `insufficient_evidence` when none is usable | Template synthesizer (no LLM) |

The broader agent roster (CEO strategy, finance, marketing, operations,
risk) remains a planned extension.

---

# 📖 Case Study

The demo client is **Corvane Group**, a fictional London-based marketing and communications agency with five client-facing divisions and three support teams.

The dataset (420 employees, 40 clients, 147 projects, 729 campaigns and five years of department results) is generated by `scripts/generate_demo_company.py` and documented in `datasets/raw/SOURCES.md`. Every name and figure is invented; any resemblance to real organisations is coincidental.

To rebrand the dashboard for another client, change `frontend/src/lib/brand.ts` and the brand palette in `frontend/src/index.css`.

---

# 🛣️ Future Roadmap

```text
Backend Foundation
       │
       ▼
Business Data Platform
       │
       ▼
ETL & Data Engineering
       │
       ▼
Business Intelligence
       │
       ▼
Machine Learning
       │
       ▼
RAG Knowledge Base
       │
       ▼
Multi-Agent AI
       │
       ▼
Executive Intelligence
       │
       ▼
Dashboard & Deployment
```

The objective is to evolve Strategix AI from a structured enterprise backend into an integrated **AI-powered Executive Decision Intelligence Platform**.

---

# 🌍 Future Industry Applications

The architecture is intended to be adaptable to multiple industries, including:

* Marketing & Communications
* Retail
* Banking
* Healthcare
* Manufacturing
* Supply Chain
* Consulting
* Telecommunications

---

# 👩‍💻 Author

**Prerna Mishra**

GitHub:
https://github.com/prerna-m01

LinkedIn:
https://linkedin.com/in/prernamishra01

---

# 📜 License

Strategix AI is licensed under the **MIT License**.

See the `LICENSE` file for the complete license text.

---

# ⭐ Project Status

🚧 **Strategix AI is under active development.**

The backend, ETL, analytics API, executive dashboard, knowledge
assistant, and decision assistant are implemented and covered by
automated tests. The revenue model awaits sufficient campaign data, and
an LLM provider and deployment are planned for later phases.
