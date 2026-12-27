from dataclasses import asdict, dataclass, field
from itertools import pairwise

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from backend.app.agents.llm import LLMProvider, TemplateSynthesizer
from backend.app.agents.nodes import (
    analytics_node,
    forecast_node,
    knowledge_node,
    make_domain_node,
    make_router_node,
    make_synthesis_node,
    strategy_node,
)
from backend.app.agents.report import build_report, build_steps
from backend.app.agents.router import DOMAINS
from backend.app.agents.state import AgentState

# The graph is a fixed 10-node chain; this bound only guards against a
# future edit accidentally introducing a cycle.
GRAPH_RECURSION_LIMIT = 15


def build_agent_graph(llm_provider: LLMProvider | None = None):
    """Builds the Strategix AI multi-agent graph: a single linear
    chain (router -> analytics -> forecast -> knowledge -> finance ->
    marketing -> operations -> risk -> strategy -> synthesis).

    Each specialist node self-gates on `active_specialists` (set by
    the router) rather than the graph itself branching/fanning out.
    For a few cheap, independent, read-only lookups this keeps
    execution order fully deterministic, avoids LangGraph fan-in/
    fan-out ordering complexity, and keeps the graph easy to read top
    to bottom -- no unnecessary autonomous loops, no uncontrolled
    tool-calling.
    """
    graph = StateGraph(AgentState)

    graph.add_node("router", make_router_node(llm_provider))
    graph.add_node("analytics", analytics_node)
    graph.add_node("forecast", forecast_node)
    graph.add_node("knowledge", knowledge_node)
    for name in DOMAINS:
        graph.add_node(name, make_domain_node(name))
    graph.add_node("strategy", strategy_node)
    graph.add_node("synthesis", make_synthesis_node(llm_provider))

    chain = [
        "router", "analytics", "forecast", "knowledge", *DOMAINS, "strategy", "synthesis", END,
    ]
    graph.set_entry_point(chain[0])
    for current, following in pairwise(chain):
        graph.add_edge(current, following)

    return graph.compile()


@dataclass
class AgentResult:
    status: str  # "answered" | "insufficient_evidence"
    query: str
    active_specialists: list[str]
    analytics: dict | None
    forecast: dict | None
    knowledge: dict | None
    final_answer: str | None
    citations: list[dict]
    message: str
    steps: list[dict] = field(default_factory=list)
    report: dict = field(default_factory=dict)
    synthesis_provider: str = ""


def describe_provider(llm_provider: LLMProvider | None) -> str:
    provider = llm_provider or TemplateSynthesizer()
    if isinstance(provider, TemplateSynthesizer):
        return "template (deterministic assembly of specialist output; no LLM configured)"
    return getattr(provider, "name", type(provider).__name__)


def run_strategix_agent_query(
    query: str, db: Session, llm_provider: LLMProvider | None = None
) -> AgentResult:
    """The real entrypoint: builds and runs the multi-agent graph for
    one query against the live database and the real RAG knowledge
    base. Mirrors run_rag_query() / run_campaign_revenue_baseline(db):
    real logic end-to-end, no mocked shortcut, and an honest
    "insufficient_evidence" result instead of a fabricated answer when
    no specialist has real grounding for the question. Read-only:
    nothing here writes to the database or to any of the wrapped
    services/pipelines.
    """
    compiled_graph = build_agent_graph(llm_provider)

    result_state = compiled_graph.invoke(
        {"query": query, "db": db},
        config={"recursion_limit": GRAPH_RECURSION_LIMIT},
    )

    return AgentResult(
        status=result_state["status"],
        query=query,
        active_specialists=sorted(result_state["active_specialists"]),
        analytics=(
            asdict(result_state["analytics_result"])
            if result_state.get("analytics_result") is not None
            else None
        ),
        forecast=(
            asdict(result_state["forecast_result"])
            if result_state.get("forecast_result") is not None
            else None
        ),
        knowledge=(
            asdict(result_state["knowledge_result"])
            if result_state.get("knowledge_result") is not None
            else None
        ),
        final_answer=result_state.get("final_answer"),
        citations=result_state.get("citations", []),
        message=result_state["message"],
        steps=build_steps(result_state),
        report=build_report(result_state),
        synthesis_provider=result_state.get("synthesis_provider")
        or describe_provider(llm_provider),
    )
