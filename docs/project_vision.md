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
| **Business Intelligence** | KPI tiles, campaign budget vs. revenue, headcount, project status, client and department breakdowns | 9 read-only analytics endpoints and a 6-page React dashboard |
| **Knowledge retrieval (RAG)** | Answers to questions about the documentation, each with the exact passage it came from | TF-IDF retrieval with extractive, cited answers |
| **Multi-agent decision support** | A question sent to the right specialists (analytics, forecast, knowledge), with every step, fact and piece of evidence shown | Fixed LangGraph workflow plus a deterministic synthesis step |
| **Machine learning** | Campaign revenue prediction, shown only once there is enough data to be honest about it | scikit-learn baseline pipeline with leakage-safe features |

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
- **Deterministic agents.** The LangGraph chain uses keyword routing
  and specialists that can only read data. There is no generated SQL
  and no autonomous loops. An `LLMProvider` hook lets an LLM be added
  later without redesigning anything.
- **Honest ML.** No model is trained until there are at least 30 usable
  rows. Features that leak the target are excluded. Results are
  measured with MAE, RMSE and R² on held-out rows.
- **Quality gates.** 211 backend tests (pytest) and 44 frontend tests
  (Vitest), plus oxlint, a TypeScript type check and an Alembic drift
  check.

**Stack:** Python 3.11, FastAPI, SQLAlchemy 2.0, PostgreSQL (psycopg 3),
Alembic, Pydantic, pandas, scikit-learn, LangGraph, JWT/bcrypt ·
React 19, TypeScript, Vite, Tailwind CSS 4, Recharts · pytest, Vitest,
uv, npm.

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
