from backend.app.agents.domain import run_domain_tool, run_strategy_step
from backend.app.agents.llm import LLMProvider, TemplateSynthesizer
from backend.app.agents.router import DOMAINS, classify_query, route_query
from backend.app.agents.state import AgentState
from backend.app.agents.tools import (
    run_analytics_tool,
    run_forecast_tool,
    run_knowledge_tool,
)


def router_node(state: AgentState) -> dict:
    """Orchestration entrypoint: decides which specialist nodes below
    actually need to run for this query. Every specialist node still
    executes (the graph is a fixed, explainable chain -- see graph.py),
    but each one self-gates on `active_specialists` set here, so a
    query that doesn't need e.g. the forecast specialist doesn't pay
    for an ML pipeline run it has no use for."""
    return {"active_specialists": classify_query(state["query"])}


def make_router_node(llm_provider: LLMProvider | None = None):
    """Router that asks Claude which specialists a question needs, falling
    back to keyword rules (router_node) without a usable provider."""

    def llm_router_node(state: AgentState) -> dict:
        active, _method = route_query(state["query"], llm_provider)
        return {"active_specialists": active}

    return llm_router_node


def analytics_node(state: AgentState) -> dict:
    """Business Intelligence specialist. Responsibility: current
    financial/operational metrics (campaign budget vs. revenue,
    department KPIs). Data source: AnalyticsService (existing
    Analytics phase) via run_analytics_tool. Input: the shared `db`
    session. Output: AnalyticsToolResult, or None if not activated."""
    if "analytics" not in state["active_specialists"]:
        return {"analytics_result": None}
    return {"analytics_result": run_analytics_tool(state["db"])}


def forecast_node(state: AgentState) -> dict:
    """Forecasting specialist. Responsibility: whether a revenue
    baseline can be trained from current campaign data, and its
    metrics if so. Data source: the existing ML pipeline (run_
    campaign_revenue_baseline) via run_forecast_tool. Input: the
    shared `db` session. Output: ForecastToolResult, or None if not
    activated. Never overrides an insufficient_data result with a
    prediction."""
    if "forecast" not in state["active_specialists"]:
        return {"forecast_result": None}
    return {"forecast_result": run_forecast_tool(state["db"])}


def knowledge_node(state: AgentState) -> dict:
    """Knowledge-retrieval specialist. Responsibility: grounded,
    citation-backed answers from the RAG knowledge base. Data source:
    the existing RAG pipeline (run_rag_query) via run_knowledge_tool.
    Input: the query text. Output: KnowledgeToolResult, or None if not
    activated. Never overrides a no_context/empty_knowledge_base
    result with an invented answer."""
    if "knowledge" not in state["active_specialists"]:
        return {"knowledge_result": None}
    # The database session lets the knowledge search include the live
    # business records, not just the documentation.
    return {"knowledge_result": run_knowledge_tool(state["query"], db=state.get("db"))}


def make_domain_node(name: str):
    """A finance, marketing, operations or risk specialist (see
    domain.py for each one's data source)."""

    def domain_node(state: AgentState) -> dict:
        if name not in state["active_specialists"]:
            return {f"{name}_result": None}
        return {f"{name}_result": run_domain_tool(name, state["db"])}

    return domain_node


def domain_results(state: AgentState) -> dict:
    """The domain specialists that ran, by name."""
    return {
        name: result for name in DOMAINS if (result := state.get(f"{name}_result")) is not None
    }


def strategy_node(state: AgentState) -> dict:
    """Ranks what the domain specialists recommend. Data source: their
    results in the state; it looks nothing up itself."""
    if "strategy" not in state["active_specialists"]:
        return {"strategy_result": None}
    return {"strategy_result": run_strategy_step(domain_results(state))}


def _build_synthesis_prompt(state: AgentState) -> tuple[str, list[dict], bool]:
    """Deterministically assembles the synthesis prompt from whatever
    specialists actually ran. Also reports whether any specialist
    produced real grounded evidence (`has_evidence`), so the caller can
    report "insufficient_evidence" honestly instead of a confident-
    sounding answer built from empty/error/no-context specialist
    results -- the same principle the RAG and ML phases already apply
    individually, carried through to the multi-agent synthesis step."""
    sections: list[str] = []
    citations: list[dict] = []
    has_evidence = False

    analytics = state.get("analytics_result")
    if analytics is not None:
        sections.append(f"[Analytics] {analytics.message}")
        if analytics.status == "ok" and (
            analytics.campaign_performance or analytics.department_kpis
        ):
            has_evidence = True

    forecast = state.get("forecast_result")
    if forecast is not None:
        if forecast.status == "trained" and forecast.metrics is not None:
            has_evidence = True
            sections.append(
                f"[Forecast] {forecast.message} "
                f"(MAE={forecast.metrics['mae']:.2f}, "
                f"RMSE={forecast.metrics['rmse']:.2f})"
            )
        else:
            sections.append(f"[Forecast] {forecast.message}")

    knowledge = state.get("knowledge_result")
    if knowledge is not None:
        sections.append(f"[Knowledge] {knowledge.message}")
        if knowledge.status == "answered" and knowledge.answer:
            has_evidence = True
            sections.append(f"[Knowledge] {knowledge.answer}")
            citations.extend(knowledge.citations)

    for name, result in domain_results(state).items():
        sections.append(f"[{name.capitalize()}] {' '.join(result.facts) or result.message}")
        if result.status == "ok":
            has_evidence = True

    strategy = state.get("strategy_result")
    if strategy is not None and strategy.recommendations:
        sections.append(
            "[Strategy] " + "\n".join(str(item) for item in strategy.recommendations)
        )

    prompt = "\n\n".join(sections) if sections else "No specialist produced any output."
    return prompt, citations, has_evidence


TEMPLATE_DESCRIPTION = "template (deterministic assembly of specialist output; no LLM configured)"
TEMPLATE_SYSTEM_PROMPT = (
    "Summarize the following specialist findings into a single "
    "grounded answer. Do not add any fact not present below."
)
CLAUDE_SYSTEM_PROMPT = (
    "You are a business analyst writing for a company executive who has no finance "
    "background. Answer the question using only the findings provided, which come "
    "from the company's database, its revenue model and its documentation.\n"
    "Start with a direct answer in one or two sentences. Then give up to three short "
    "bullet points of supporting facts, and up to three practical next steps that "
    "follow from those facts; when prioritised recommendations are given, build on those "
    "and keep their order. Use numbers exactly as given; write money in the "
    "currency given and round large amounts (for example $47.1M); never add amounts in "
    "different currencies. Explain any term a non-specialist may "
    "not know in a few words. If the findings do not cover part of the question, say "
    "so plainly instead of guessing. Never invent figures. Keep it under 200 words."
)


def _claude_brief(query: str, state: AgentState) -> str:
    """Everything Claude may use: the question plus the specialists' facts."""
    from backend.app.agents.report import analytics_digest, build_report

    report = build_report(state)
    parts = [f"Question: {query}"]
    analytics = state.get("analytics_result")
    if analytics is not None and analytics.status == "ok":
        parts.append("Business figures:\n" + "\n".join(f"- {line}" for line in analytics_digest(analytics)))
    for name, result in domain_results(state).items():
        if result.facts:
            parts.append(f"{name.capitalize()}:\n" + "\n".join(f"- {fact}" for fact in result.facts))
    strategy = state.get("strategy_result")
    if strategy is not None and strategy.recommendations:
        parts.append(
            "Prioritised recommendations (fixed rules):\n"
            + "\n".join(f"- {item}" for item in strategy.recommendations)
        )
    for title, key in (
        ("Revenue model", "predictions"),
        ("Documentation and records", "retrieved_evidence"),
    ):
        if report[key]:
            parts.append(f"{title}:\n" + "\n".join(f"- {line}" for line in report[key]))
    return "\n\n".join(parts)


def make_synthesis_node(llm_provider: LLMProvider | None = None):
    """Final synthesis node. Combines whatever the activated
    specialists returned into one answer, and reports source
    citations (currently only the knowledge specialist produces any).
    Uses `llm_provider` (default: TemplateSynthesizer, a non-LLM
    passthrough -- see llm.py) to turn the assembled, strictly-factual
    prompt into the final answer text. Returns "insufficient_evidence"
    rather than calling the provider at all when no specialist
    produced real evidence, so a real LLM provider (once one exists)
    is never asked to "fill in" a gap with invented content."""
    provider = llm_provider or TemplateSynthesizer()

    def synthesis_node(state: AgentState) -> dict:
        prompt, citations, has_evidence = _build_synthesis_prompt(state)

        if not has_evidence:
            activated = ", ".join(sorted(state["active_specialists"]))
            return {
                "status": "insufficient_evidence",
                "final_answer": None,
                "citations": [],
                "message": (
                    f"None of the activated specialists ({activated}) "
                    "returned usable evidence for this query."
                ),
            }

        if isinstance(provider, TemplateSynthesizer):
            return {
                "status": "answered",
                "final_answer": provider.generate(TEMPLATE_SYSTEM_PROMPT, prompt),
                "citations": citations,
                "message": "Synthesized from specialist output.",
                "synthesis_provider": TEMPLATE_DESCRIPTION,
            }

        from backend.app.llm.claude import LLMError

        try:
            answer = provider.generate(
                CLAUDE_SYSTEM_PROMPT, _claude_brief(state.get("query", ""), state)
            )
        except LLMError as error:
            return {
                "status": "answered",
                "final_answer": TemplateSynthesizer().generate(TEMPLATE_SYSTEM_PROMPT, prompt),
                "citations": citations,
                "message": f"Claude was unavailable ({error}); showing the template summary.",
                "synthesis_provider": f"{TEMPLATE_DESCRIPTION} (Claude unavailable)",
            }

        return {
            "status": "answered",
            "final_answer": answer,
            "citations": citations,
            "message": "Answer written by Claude from the specialists' findings.",
            "synthesis_provider": getattr(provider, "name", type(provider).__name__),
        }

    return synthesis_node
