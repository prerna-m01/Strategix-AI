# Decision Assistant (multi-agent workflow)

## Current state (December 2026)

- **Claude routes and writes.** With `ANTHROPIC_API_KEY` set, Claude picks the specialists (structured output limited to the known names) and writes the answer and next steps from a digest of their findings. Without a key, keyword routing and a deterministic template are used.
- **Specialists are read-only:** analytics (AnalyticsService), forecast (the gradient-boosting revenue model) and knowledge (hybrid search including live business records).
- **Domain specialists** (`domain.py`) each return facts and rule-based recommendations for one area:

  | Specialist | Data source |
  |---|---|
  | Finance | Latest money and margin KPIs, active client contracts, salaries (`AnalyticsService`, `ClientRepository`) and falling financial KPIs (`AlertService`) |
  | Marketing | Campaign budgets and revenue per channel (`AnalyticsService`), finished campaigns that lost money |
  | Operations | Headcount per department and projects per stage (`AnalyticsService`), departments without staff |
  | Risk | Every alert rule (`AlertService`) |

- **Strategy step:** runs after any domain specialist and ranks their recommendations by priority, each one once. A strategy question ("What should we prioritise?") runs all four first. It adds nothing of its own.
- **Report:** separates verified facts, retrieved evidence, predictions and recommendations.
- **Unmatched questions** go to the knowledge search alone, the one specialist that can tell it has no answer. (Before, every specialist ran and an unrelated question looked answered.)
- **No evidence, no answer:** when no specialist finds real evidence the result is `insufficient_evidence` and Claude is not called.
- Code: `graph.py`, `nodes.py`, `domain.py`, `router.py`, `report.py`, and `backend/app/llm/claude.py`. See `docs/architecture.md`.

The notes below are the original sprint write-up, kept for history.

---

## Sprint 7 — LangGraph Multi-Agent System

This documents the decisions made building the first multi-agent
workflow, grounded only in what the project already supports (Sprint
6's RAG knowledge base, the ML baseline pipeline, and the Analytics
service) -- not an assumed architecture.

## What already existed (Phase 1 findings)

- No LLM/chat-model dependency or API key exists anywhere in this
  project. `pyproject.toml` had no LangChain/LangGraph/Gemini/etc.
  dependency before this phase (they are listed only under the
  README's "Planned AI Stack" -- aspirational, not installed), and
  `config/settings.py` has no LLM API key field.
- `langgraph` has been added as a real dependency for this phase
  (`pyproject.toml`). No other new runtime dependency was introduced.
- Three real, already-working capabilities exist to ground agents in:
  `AnalyticsService` (business/financial metrics), the ML baseline
  pipeline (`run_campaign_revenue_baseline`), and the RAG pipeline
  (`run_rag_query`). All three already have their own honest
  "insufficient data" / "no context" reporting -- this phase preserves
  that rather than re-deciding it.

## Agents (Phase 2)

| Agent | Responsibility | Data source | Input | Output |
|---|---|---|---|---|
| Analytics (BI) specialist | Current financial/operational metrics | `AnalyticsService.campaign_budget_vs_revenue` + `.department_kpi_latest` | `db` session | `AnalyticsToolResult` |
| Forecast specialist | Whether a revenue baseline can be trained, and its metrics if so | `run_campaign_revenue_baseline` (existing ML pipeline) | `db` session | `ForecastToolResult` |
| Knowledge specialist | Grounded, cited answers from the RAG knowledge base | `run_rag_query` (existing RAG pipeline) | query text | `KnowledgeToolResult` |

No CEO/executive-strategy agent, no operations agent, and no
marketing-specific agent were created: the project has no operations
or marketing-specific data source of its own yet (operations/marketing
questions are served by the same Analytics service), and a distinct
"CEO strategy" synthesis agent is explicitly Sprint 8 scope.

**How agents communicate:** through a single shared `AgentState`
(TypedDict) that flows through the graph. Each specialist reads the
query/`db` from state and writes back only its own result key
(`analytics_result` / `forecast_result` / `knowledge_result`) -- there
is no direct agent-to-agent call.

**Final synthesis:** `nodes.py::make_synthesis_node` collects whatever
specialists actually ran, builds a strictly-factual prompt from their
own messages/answers (never inventing a fact not already present in
one of them), and reports `citations` (currently only the knowledge
specialist produces any -- source file, title, chunk index, score,
propagated unchanged from RAG). If no specialist produced real
evidence (empty/error/no-context results only), the overall result is
`insufficient_evidence` with `final_answer=None` -- the provider is
never asked to synthesize from nothing.

## Graph architecture (Phase 3)

```
router -> analytics -> forecast -> knowledge -> synthesis -> END
```

A single fixed linear chain, not a fan-out/fan-in graph. The `router`
node decides which specialists are actually relevant
(`router.classify_query`, deterministic keyword matching) and writes
that decision into `active_specialists`; each specialist node then
self-gates on that set rather than the graph itself branching. This
was chosen over LangGraph conditional/parallel edges because, for
three cheap independent read-only lookups, a fixed chain is simpler to
reason about, trivially unit-testable node-by-node, and avoids
LangGraph fan-in ordering complexity entirely. No checkpointer is
configured -- the graph runs once per call, in memory, the same
per-call-recomputation pattern the RAG and ML phases already use.

Routing (`router.classify_query`) is deterministic keyword matching,
not an LLM call: this keeps orchestration itself fully explainable and
testable without depending on a provider. If no keyword matches, every
specialist is activated (under-routing risks starving the synthesis
step of real evidence, which is worse than one extra read-only
lookup).

Error handling: each tool (`tools.py`) catches its own exceptions and
returns a `status="error"` result rather than raising -- one clear
error boundary, tested directly, so a single specialist failing (e.g.
a DB error) cannot crash the whole graph or the other specialists.

## LLM integration (Phase 6)

`llm.py` defines an `LLMProvider` Protocol (`generate(system_prompt,
user_prompt) -> str`). The default implementation, `TemplateSynthesizer`,
is **not an LLM** -- it returns the deterministically-built prompt
unchanged, for the same reason RAG's `embeddings.py` uses TF-IDF
instead of assuming an embedding-model API: no LLM provider or API key
is configured anywhere in this project yet, and inventing one here
would violate "do not assume a provider that doesn't exist."

`build_agent_graph()` / `run_strategix_agent_query()` accept an
`llm_provider` argument, so a real provider (e.g. Gemini, per the
README's "Planned AI Stack") is a drop-in replacement later -- one new
class conforming to `LLMProvider`, no change to `nodes.py` or
`graph.py`. Tests inject a fake, deterministic provider to verify the
synthesis node actually calls `provider.generate(...)` and uses its
result, without any live/paid API call.

## Read-only guarantee (Phase 5)

Every tool in `tools.py` only calls existing read methods
(`AnalyticsService` has no write methods; `run_campaign_revenue_baseline`
only trains an in-memory `DummyRegressor`, it does not persist
anything; `run_rag_query` only reads files and computes in-memory
vectors). Nothing in this module executes SQL directly, and nothing
writes to the database, ETL data, or trained models.

## Known limitations

1. Routing is keyword-based, not semantic -- a query phrased
   unusually may route to the wrong (or every) specialist. This
   mirrors the RAG phase's own documented TF-IDF (lexical, not
   semantic) limitation.
2. The default synthesis provider is not an LLM; it can organize and
   quote specialist output but cannot paraphrase or reason beyond it.
   See "LLM integration" above.
3. Only three specialists exist, reflecting only what the project
   already supports. Operations- or marketing-specific agents, and a
   CEO/executive-strategy synthesis agent, are not built here (Sprint
   8 scope).
4. Exposed since 2026-10-20 as `POST /api/v1/ai/decision/query`
   (authenticated) and the frontend Decision Assistant page.
   `AgentResult` now also carries `steps` (per-node ran/skipped status)
   and a `report` (`report.py`) that separates verified facts,
   retrieved evidence, predictions and rule-based recommendations --
   all derived deterministically from specialist output. The graph is
   invoked with a recursion limit as a guard against accidental cycles.
