# Strategix AI: Project Brief

*An AI decision-intelligence platform for executives, demonstrated with
Corvane Group, a fictional marketing and communications agency.*

---

## What

Strategix AI is a full-stack platform that turns an enterprise's
structured business data into answers an executive can act on. It
brings together four kinds of capability in one product:

| Capability | What it gives an executive | How it is built today |
| --- | --- | --- |
| **Business Intelligence** | Summary cards, campaign results by channel, yearly department results, people and clients | Read-only analytics, alerts and an exportable executive report, and a one-page branded React dashboard |
| **Knowledge retrieval (RAG)** | Plain-language answers about the company and the dashboard | Hybrid search (local embeddings + TF-IDF) over docs and live records; Claude writes the answer |
| **Multi-agent decision support** | A question sent to the right specialists (finance, marketing, operations, risk, analytics, forecast, knowledge), whose recommendations a strategy step ranks, with an answer, next steps and every finding shown | LangGraph workflow; Claude routes and writes, with keyword and template fallbacks |
| **Machine learning** | An estimate of what a new campaign would earn, with a likely range | Gradient boosting on finished campaigns, served only when it beats a mean baseline (R² 0.72 vs −0.01) |

The demo client is **Corvane Group**, a fictional London-based agency
with five client-facing divisions (Creative Studio, Media & Performance,
Data & Analytics, Digital Experience, Health Communications) and three
support teams. Its people, clients, projects, campaigns and five years of
results are invented demo data, all in US dollars.

## Why

Large organisations hold their data in separate functions: finance,
marketing, HR, client management, projects and campaigns. Dashboards
show what happened. Executives still have to connect the pieces
themselves to answer:

- What is happening, and why?
- Where are the risks and the opportunities?
- What should we do next?

Strategix AI demonstrates an intelligent layer that answers those
questions across functions. **Every AI answer stays grounded in real
data.** When the data or evidence is missing, the system says
"insufficient evidence" instead of inventing an answer. This
trustworthiness is the project's main design principle and the thing
it most wants to show.

It is also a portfolio piece. It demonstrates end-to-end ability to
take one problem through backend engineering, data engineering, BI, ML,
RAG, agents and frontend.

## How

**Architecture (layered, bottom to top)**

```text
Synthetic CSV datasets ──► ETL (validate → transform → idempotent load)
                                   │
                         PostgreSQL + Alembic migrations
                                   │
                SQLAlchemy models → repositories → services
                                   │
             FastAPI  (/api/v1, JWT auth on every business & AI route)
   ┌───────────┬──────────────┬─────────────────┬──────────────┬──────────┐
 CRUD APIs   Analytics     Knowledge (RAG)   Decision (agents)  ML status  System status
                                   │
              React 19 + TypeScript + Tailwind + Recharts dashboard
```

**Key engineering decisions**

- **Layered backend.** Each layer has one job: API, schema validation,
  service logic, repository queries, ORM models.
- **Safe, repeatable ETL.** Loads run in dependency order and are
  idempotent (existing rows are skipped, never overwritten). If a
  company name is ambiguous, the load stops rather than guessing. It
  never merges or deletes data.
- **Grounded agents.** The LangGraph chain runs specialists that can
  only read data; Claude routes and writes from their findings only,
  with no generated SQL and no autonomous loops. Without an API key the
  same chain runs on keyword routing and templates.
- **Honest ML.** The model learns from finished campaigns only, excludes
  features that leak the target, and serves estimates only when it beats
  a mean baseline on held-out campaigns.
- **Quality gates.** Over 400 backend tests (pytest) and 60 frontend tests
  (Vitest), oxlint, a TypeScript type check, an Alembic drift check and
  a Docker build, all in CI.

**Stack:** Python 3.11, FastAPI, SQLAlchemy 2.0, PostgreSQL (psycopg 3),
Alembic, Pydantic, pandas, scikit-learn, fastembed, LangGraph,
Anthropic SDK (Claude), JWT/bcrypt ·
React 19, TypeScript, Vite, Tailwind CSS 4, Recharts · pytest, Vitest,
uv, npm, Docker, GitHub Actions, Render.

## When

| Period | Milestone |
| --- | --- |
| Aug 2026 (week 1) | Backend foundation: FastAPI, PostgreSQL, SQLAlchemy, Alembic, JWT auth |
| Aug 2026 (weeks 2–3) | Business domain model (companies → departments, employees, clients → projects → campaigns, KPIs) and ETL ingestion |
| Sep 2026 | Analytics API, RAG knowledge assistant, multi-agent workflow, ML pipeline, integrations ("phase 6") |
| Oct–Nov 2026 | Six-page executive dashboard, AI/ML/system APIs, demo-data tooling, hardening and documentation |
| Dec 2026 | Corvane Group demo dataset, CI, branded single-page dashboard in plain language |
| Next | LLM provider, deployment with a live demo link, role-based access |

## Who

- **Built by:** Prerna Mishra
  ([GitHub](https://github.com/prerna-m01) ·
  [LinkedIn](https://linkedin.com/in/prernamishra01)). Design,
  backend, data, AI and frontend.
- **Built for:** C-suite and senior leaders (CEO, CFO, CMO, COO) who
  need cross-functional insight. Also for recruiters and engineering
  reviewers evaluating full-stack AI engineering skills.
- **Demo client:** Corvane Group, a fictional company. Every name and
  figure is invented.
