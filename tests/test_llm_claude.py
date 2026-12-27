"""Claude integration, tested with a fake client: no network, no cost."""

import json
from types import SimpleNamespace

import pytest

from backend.app.agents.nodes import make_synthesis_node
from backend.app.agents.report import build_report
from backend.app.agents.router import route_query
from backend.app.agents.tools import AnalyticsToolResult, KnowledgeToolResult
from backend.app.config.settings import settings
from backend.app.llm import claude as claude_module
from backend.app.llm.claude import FALLBACK_BETA, ClaudeProvider, LLMError
from backend.app.rag.pipeline import build_knowledge_base, run_rag_query


def _response(text: str, stop_reason: str = "end_turn"):
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=text)],
    )


class FakeClient:
    def __init__(self, response):
        self.calls = []
        self._response = response
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        return self._response


class FakeProvider:
    """Stands in for ClaudeProvider in pipeline tests."""

    name = "Claude (fake)"

    def __init__(self, text="Written answer.", json_result=None, fail=False):
        self.text = text
        self.json_result = json_result or {"specialists": ["analytics"]}
        self.fail = fail
        self.calls = []

    def generate(self, system_prompt, user_prompt):
        self.calls.append(user_prompt)
        if self.fail:
            raise LLMError("API down")
        return self.text

    def generate_json(self, system_prompt, user_prompt, schema):
        self.calls.append(user_prompt)
        if self.fail:
            raise LLMError("API down")
        return self.json_result


# ------------------------------------------------------------------ provider


def test_provider_sends_model_effort_and_refusal_fallback():
    client = FakeClient(_response("Hello"))
    provider = ClaudeProvider(client=client, model="claude-opus-5-5", effort="medium", max_tokens=500)

    assert provider.generate("system", "user question") == "Hello"

    call = client.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["max_tokens"] == 500
    assert call["output_config"] == {"effort": "medium"}
    assert call["betas"] == [FALLBACK_BETA]
    assert call["fallbacks"] == "default"
    assert call["messages"] == [{"role": "user", "content": "user question"}]


def test_provider_raises_on_refusal_and_truncation():
    for stop_reason in ("refusal", "max_tokens"):
        provider = ClaudeProvider(client=FakeClient(_response("partial", stop_reason)))
        with pytest.raises(LLMError):
            provider.generate("system", "question")


def test_provider_json_uses_structured_output():
    client = FakeClient(_response(json.dumps({"specialists": ["forecast"]})))
    schema = {"type": "object"}

    result = ClaudeProvider(client=client).generate_json("system", "question", schema)

    assert result == {"specialists": ["forecast"]}
    assert client.calls[0]["output_config"]["format"] == {"type": "json_schema", "schema": schema}


def test_no_provider_without_api_key(monkeypatch):
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", None)
    monkeypatch.setattr(claude_module, "_provider", None)

    assert claude_module.get_llm_provider() is None


# -------------------------------------------------------------------- router


def test_router_uses_claude_choice():
    chosen, method = route_query("How are we doing?", FakeProvider(json_result={"specialists": ["forecast"]}))

    assert (chosen, method) == ({"forecast"}, "claude")


def test_router_falls_back_to_keywords_when_claude_fails_or_picks_nothing():
    for provider in (FakeProvider(fail=True), FakeProvider(json_result={"specialists": []})):
        chosen, method = route_query("What is Strategix AI?", provider)
        assert method == "keywords"
        assert "knowledge" in chosen


# ----------------------------------------------------------------- synthesis

_STATE = {
    "query": "What is Strategix AI?",
    "active_specialists": {"knowledge"},
    "knowledge_result": KnowledgeToolResult(
        status="answered", answer="Grounded text.", citations=[], message="ok"
    ),
}


def test_synthesis_uses_claude_and_names_it():
    provider = FakeProvider(text="Claude's summary.")

    result = make_synthesis_node(provider)(dict(_STATE))

    assert result["final_answer"] == "Claude's summary."
    assert result["synthesis_provider"] == "Claude (fake)"
    assert "Question: What is Strategix AI?" in provider.calls[0]


def test_synthesis_falls_back_to_template_when_claude_fails():
    result = make_synthesis_node(FakeProvider(fail=True))(dict(_STATE))

    assert result["status"] == "answered"
    assert "Grounded text." in result["final_answer"]
    assert "Claude unavailable" in result["synthesis_provider"]


def test_report_caps_loss_recommendations():
    campaigns = [
        {"campaign_name": f"C{i}", "status": "completed", "budget": 100.0,
         "revenue_generated": 50.0 - i, "net_return": -50.0 - i, "roi_percent": -50.0 - i,
         "currency": "USD"}
        for i in range(10)
    ]
    state = {
        "analytics_result": AnalyticsToolResult(
            status="ok", campaign_performance=campaigns, department_kpis=[], message="ok"
        )
    }

    recommendations = build_report(state)["recommendations"]

    reviews = [line for line in recommendations if line.startswith("Review ")]
    assert len(reviews) == 3
    assert reviews[0].startswith("Review C9")  # largest loss first
    assert any("10 running or finished campaigns" in line for line in recommendations)


# ----------------------------------------------------------- knowledge answers

DOC = "# Facts\n\nThe Maple Tree Company sells maple syrup harvested every spring.\n"


def _kb(tmp_path):
    path = tmp_path / "facts.md"
    path.write_text(DOC, encoding="utf-8")
    return build_knowledge_base([path], semantic_embedder=None)


def test_knowledge_answer_written_by_claude_when_passages_found(tmp_path):
    provider = FakeProvider(text="They sell maple syrup, harvested each spring.")

    result = run_rag_query("What does the maple company sell?", _kb(tmp_path), provider)

    assert result.status == "answered"
    assert result.generator == "claude"
    assert result.answer == "They sell maple syrup, harvested each spring."
    assert "maple syrup harvested every spring" in provider.calls[0]


def test_knowledge_never_asks_claude_about_unrelated_questions(tmp_path):
    provider = FakeProvider()

    result = run_rag_query("quarterly tax filing deadline extension form", _kb(tmp_path), provider)

    assert result.status == "no_context"
    assert provider.calls == []


def test_knowledge_falls_back_to_quotes_when_claude_fails(tmp_path):
    result = run_rag_query("What does the maple company sell?", _kb(tmp_path), FakeProvider(fail=True))

    assert result.generator == "extractive"
    assert "maple syrup" in result.answer
