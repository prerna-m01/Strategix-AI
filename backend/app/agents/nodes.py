from backend.app.agents.llm import LLMProvider, TemplateSynthesizer
from backend.app.agents.router import classify_query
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
    return {"knowledge_result": run_knowledge_tool(state["query"])}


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

    prompt = "\n\n".join(sections) if sections else "No specialist produced any output."
    return prompt, citations, has_evidence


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

        system_prompt = (
            "Summarize the following specialist findings into a single "
            "grounded answer. Do not add any fact not present below."
        )
        answer = provider.generate(system_prompt, prompt)

        return {
            "status": "answered",
            "final_answer": answer,
            "citations": citations,
            "message": "Synthesized from specialist output.",
        }

    return synthesis_node
