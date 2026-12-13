import pytest

from backend.app.agents.graph import build_agent_graph, run_strategix_agent_query
from backend.app.agents.llm import TemplateSynthesizer
from backend.app.agents.nodes import (
    _build_synthesis_prompt,
    analytics_node,
    forecast_node,
    knowledge_node,
    make_synthesis_node,
    router_node,
)
from backend.app.agents.router import classify_query
from backend.app.agents.tools import (
    AnalyticsToolResult,
    ForecastToolResult,
    KnowledgeToolResult,
    run_analytics_tool,
    run_forecast_tool,
    run_knowledge_tool,
)
from backend.app.database.session import SessionLocal
from backend.app.ml.config import MIN_TRAINING_ROWS


class FakeLLMProvider:
    """Deterministic stand-in for a real LLM provider -- proves the
    synthesis node actually calls provider.generate(...) and uses its
    result, without any live/paid API call."""

    def __init__(self):
        self.calls = []

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        return "FAKE-LLM-ANSWER"


# ---------------------------------------------------------------------------
# 1. Routing decisions (deterministic, no DB needed)
# ---------------------------------------------------------------------------


def test_classify_query_routes_analytics_keywords():
    assert classify_query("What is our department headcount?") >= {"analytics"}


def test_classify_query_routes_forecast_keywords():
    assert classify_query("Can you predict the trend for next quarter?") == {"forecast"}


def test_classify_query_routes_knowledge_keywords():
    assert "knowledge" in classify_query("What is Strategix AI?")


def test_classify_query_falls_back_to_all_specialists_when_no_keyword_matches():
    assert classify_query("xyzzy plugh qux") == {"analytics", "forecast", "knowledge"}


def test_classify_query_matches_whole_words_only():
    # "roi" sits inside "heroic" and "android"; neither is a financial question.
    assert classify_query("Tell me about the heroic android launch") == {
        "analytics",
        "forecast",
        "knowledge",
    }
    assert classify_query("What is our ROI?") == {"analytics"}


def test_classify_query_still_matches_plurals_and_word_endings():
    assert classify_query("Which campaigns and clients cost the most?") == {"analytics"}
    assert classify_query("Show spending by department") == {"analytics"}
    assert classify_query("Is forecasting reliable here?") == {"forecast"}


def test_classify_query_generic_openers_do_not_add_knowledge_to_specific_questions():
    assert classify_query("What is the forecast for next year?") == {"forecast"}
    assert classify_query("Explain the revenue trend") == {"analytics", "forecast"}
    assert classify_query("What is Strategix AI?") == {"knowledge"}
    assert classify_query("Explain how the login works") == {"knowledge"}


# ---------------------------------------------------------------------------
# 2 & 3. Individual tool behavior + input/output schema (real DB / real RAG,
# no mocking of business logic)
# ---------------------------------------------------------------------------


def test_run_analytics_tool_returns_ok_schema_against_real_db():
    db = SessionLocal()
    try:
        result = run_analytics_tool(db)

        assert isinstance(result, AnalyticsToolResult)
        assert result.status == "ok"
        assert isinstance(result.campaign_performance, list)
        assert isinstance(result.department_kpis, list)
        assert result.message
    finally:
        db.close()


def test_run_forecast_tool_reports_insufficient_data_on_empty_db(sqlite_db):
    """With fewer than MIN_TRAINING_ROWS campaigns (here: an isolated,
    empty database), the forecast tool must pass the insufficient_data
    status through unchanged, not paper over it."""
    result = run_forecast_tool(sqlite_db)

    assert isinstance(result, ForecastToolResult)
    assert result.status == "insufficient_data"
    assert result.row_count < MIN_TRAINING_ROWS
    assert result.metrics is None


def test_run_knowledge_tool_returns_answered_schema_for_real_production_query():
    result = run_knowledge_tool("What is Strategix AI?")

    assert isinstance(result, KnowledgeToolResult)
    assert result.status == "answered"
    assert result.answer
    assert result.citations
    for citation in result.citations:
        assert citation["source_path"]


def test_run_knowledge_tool_returns_no_context_for_irrelevant_query():
    result = run_knowledge_tool(
        "What is the capital of France and how many moons does Jupiter have?"
    )

    assert result.status == "no_context"
    assert result.answer is None
    assert result.citations == []


# ---------------------------------------------------------------------------
# 6. Specialist-agent failure handling
# ---------------------------------------------------------------------------


def test_run_analytics_tool_handles_underlying_failure_without_raising(monkeypatch):
    def _raise(self):
        raise RuntimeError("simulated analytics failure")

    monkeypatch.setattr(
        "backend.app.services.analytics_service.AnalyticsService.campaign_budget_vs_revenue",
        _raise,
    )

    db = SessionLocal()
    try:
        result = run_analytics_tool(db)
    finally:
        db.close()

    assert result.status == "error"
    assert "simulated analytics failure" in result.message
    assert result.campaign_performance == []


def test_run_forecast_tool_handles_underlying_failure_without_raising(monkeypatch):
    monkeypatch.setattr(
        "backend.app.agents.tools.run_campaign_revenue_baseline",
        lambda db: (_ for _ in ()).throw(RuntimeError("simulated forecast failure")),
    )

    db = SessionLocal()
    try:
        result = run_forecast_tool(db)
    finally:
        db.close()

    assert result.status == "error"
    assert "simulated forecast failure" in result.message


def test_run_knowledge_tool_handles_underlying_failure_without_raising(monkeypatch):
    monkeypatch.setattr(
        "backend.app.agents.tools.run_rag_query",
        lambda query: (_ for _ in ()).throw(RuntimeError("simulated rag failure")),
    )

    result = run_knowledge_tool("anything")

    assert result.status == "error"
    assert "simulated rag failure" in result.message


def test_agent_graph_survives_a_specialist_failure(monkeypatch):
    """One specialist failing must not crash the graph or block the
    others: forecast is broken here, but knowledge (also activated)
    still produces real evidence, so the overall query is still
    answered."""
    monkeypatch.setattr(
        "backend.app.agents.tools.run_campaign_revenue_baseline",
        lambda db: (_ for _ in ()).throw(RuntimeError("simulated forecast failure")),
    )

    db = SessionLocal()
    try:
        result = run_strategix_agent_query(
            "Explain the forecast trend -- what is Strategix AI?", db
        )
    finally:
        db.close()

    assert "forecast" in result.active_specialists
    assert result.forecast["status"] == "error"
    assert result.status == "answered"  # knowledge specialist still grounded it


# ---------------------------------------------------------------------------
# 7. RAG no-context propagation
# ---------------------------------------------------------------------------


def test_agent_graph_propagates_rag_no_context_as_insufficient_evidence():
    db = SessionLocal()
    try:
        result = run_strategix_agent_query(
            "What is the capital of France and how many moons does Jupiter have?",
            db,
        )
    finally:
        db.close()

    assert result.active_specialists == ["knowledge"]
    assert result.knowledge["status"] == "no_context"
    assert result.status == "insufficient_evidence"
    assert result.final_answer is None
    assert result.citations == []


# ---------------------------------------------------------------------------
# 8. ML insufficient-data propagation
# ---------------------------------------------------------------------------


def test_agent_graph_propagates_ml_insufficient_data_as_insufficient_evidence(sqlite_db):
    result = run_strategix_agent_query("Predict the trend for next quarter", sqlite_db)

    assert result.active_specialists == ["forecast"]
    assert result.forecast["status"] == "insufficient_data"
    assert result.status == "insufficient_evidence"
    assert result.final_answer is None


# ---------------------------------------------------------------------------
# 9. Final synthesis (unit level, no DB)
# ---------------------------------------------------------------------------


def test_build_synthesis_prompt_reports_no_evidence_when_all_specialists_empty():
    state = {
        "active_specialists": {"analytics"},
        "analytics_result": AnalyticsToolResult(
            status="ok", campaign_performance=[], department_kpis=[], message="Retrieved 0 campaign record(s) and 0 department KPI(s)."
        ),
    }

    prompt, citations, has_evidence = _build_synthesis_prompt(state)

    assert has_evidence is False
    assert citations == []


def test_build_synthesis_prompt_collects_citations_from_knowledge_result():
    state = {
        "active_specialists": {"knowledge"},
        "knowledge_result": KnowledgeToolResult(
            status="answered",
            answer="Some grounded answer text.",
            citations=[{"source_path": "README.md", "title": "README.md", "chunk_index": 0, "score": 0.5}],
            message="Answer grounded in 1 source chunk(s).",
        ),
    }

    prompt, citations, has_evidence = _build_synthesis_prompt(state)

    assert has_evidence is True
    assert "Some grounded answer text." in prompt
    assert citations == state["knowledge_result"].citations


# ---------------------------------------------------------------------------
# 10. Deterministic mocked LLM behavior
# ---------------------------------------------------------------------------


def test_synthesis_node_uses_injected_llm_provider_when_evidence_exists():
    fake_provider = FakeLLMProvider()
    node = make_synthesis_node(fake_provider)
    state = {
        "active_specialists": {"knowledge"},
        "knowledge_result": KnowledgeToolResult(
            status="answered",
            answer="Grounded text.",
            citations=[],
            message="Answer grounded in 1 source chunk(s).",
        ),
    }

    result = node(state)

    assert len(fake_provider.calls) == 1
    assert result["final_answer"] == "FAKE-LLM-ANSWER"
    assert result["status"] == "answered"


def test_synthesis_node_never_calls_provider_when_no_evidence():
    fake_provider = FakeLLMProvider()
    node = make_synthesis_node(fake_provider)
    state = {"active_specialists": {"forecast"}, "forecast_result": None}

    result = node(state)

    assert fake_provider.calls == []
    assert result["status"] == "insufficient_evidence"
    assert result["final_answer"] is None


def test_default_template_synthesizer_echoes_prompt_without_inventing_content():
    synthesizer = TemplateSynthesizer()

    output = synthesizer.generate("system prompt", "the exact assembled prompt")

    assert output == "the exact assembled prompt"


# ---------------------------------------------------------------------------
# 1 (state init) / 11 (read-only) / 12 (end-to-end)
# ---------------------------------------------------------------------------


def test_router_node_initializes_active_specialists_in_state():
    state = {"query": "What is our department headcount?"}

    update = router_node(state)

    assert update["active_specialists"] == classify_query(state["query"])


def test_specialist_nodes_are_no_ops_when_not_activated():
    state = {"query": "irrelevant", "active_specialists": set()}

    assert analytics_node(state) == {"analytics_result": None}
    assert forecast_node(state) == {"forecast_result": None}
    assert knowledge_node(state) == {"knowledge_result": None}


def test_agent_graph_read_only_does_not_change_department_kpi_row_count():
    db = SessionLocal()
    try:
        before = len(run_analytics_tool(db).department_kpis)
        run_strategix_agent_query("What is our department headcount and KPI performance?", db)
        after = len(run_analytics_tool(db).department_kpis)
    finally:
        db.close()

    assert before == after


def test_run_strategix_agent_query_end_to_end_answered():
    db = SessionLocal()
    try:
        result = run_strategix_agent_query("What is Strategix AI?", db)
    finally:
        db.close()

    assert result.status == "answered"
    assert result.final_answer
    assert result.citations
    assert result.knowledge["status"] == "answered"


def test_run_strategix_agent_query_end_to_end_insufficient_evidence(sqlite_db):
    result = run_strategix_agent_query("Predict the trend for next quarter", sqlite_db)

    assert result.status == "insufficient_evidence"
    assert result.final_answer is None
    assert result.citations == []


def test_build_agent_graph_compiles():
    graph = build_agent_graph()

    assert graph is not None
