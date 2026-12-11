ANALYTICS_KEYWORDS = (
    "revenue",
    "budget",
    "roi",
    "salary",
    "headcount",
    "department",
    "campaign",
    "client",
    "project",
    "kpi",
    "cost",
    "spend",
    "financial",
)

FORECAST_KEYWORDS = (
    "forecast",
    "predict",
    "prediction",
    "baseline model",
    "trend",
    "projection",
    "future revenue",
)

KNOWLEDGE_KEYWORDS = (
    "what is",
    "explain",
    "describe",
    "documentation",
    "architecture",
    "overview",
    "strategix ai",
    "roadmap",
)

SPECIALISTS = ("analytics", "forecast", "knowledge")


def classify_query(query: str) -> set[str]:
    """Deterministic keyword routing: decides which specialist nodes a
    query actually needs, rather than every question paying the cost
    of every data source. If nothing matches, every specialist is
    activated instead of the query being silently under-served by a
    routing miss -- under-supplying evidence risks the synthesis node
    having nothing real to ground an answer in, which is worse than
    running one extra read-only lookup."""
    lowered = query.lower()
    active = set()

    if any(keyword in lowered for keyword in ANALYTICS_KEYWORDS):
        active.add("analytics")
    if any(keyword in lowered for keyword in FORECAST_KEYWORDS):
        active.add("forecast")
    if any(keyword in lowered for keyword in KNOWLEDGE_KEYWORDS):
        active.add("knowledge")

    return active if active else set(SPECIALISTS)


ROUTING_SCHEMA = {
    "type": "object",
    "properties": {
        "specialists": {
            "type": "array",
            "items": {"type": "string", "enum": list(SPECIALISTS)},
        }
    },
    "required": ["specialists"],
    "additionalProperties": False,
}

ROUTING_SYSTEM_PROMPT = (
    "You route a business question to the specialists that can answer it. "
    "analytics: current figures from the database (campaign spend and revenue, "
    "returns, department results such as revenue, margin, retention, headcount). "
    "forecast: the campaign revenue prediction model (estimates, its accuracy, "
    "what drives revenue). knowledge: written information about the company, its "
    "clients, projects, staff and departments, and how this dashboard works. "
    "Pick every specialist the question needs, and only those."
)


def route_query(query: str, llm_provider=None) -> tuple[set[str], str]:
    """Which specialists to run, and how that was decided.

    Uses Claude when a provider that supports JSON output is given; the
    answer is constrained to the known specialist names. Falls back to the
    keyword rules when there is no provider, Claude fails, or it picks none.
    """
    from backend.app.llm.claude import LLMError

    if llm_provider is not None and hasattr(llm_provider, "generate_json"):
        try:
            result = llm_provider.generate_json(
                ROUTING_SYSTEM_PROMPT, f"Question: {query}", ROUTING_SCHEMA
            )
            chosen = {name for name in result.get("specialists", []) if name in SPECIALISTS}
            if chosen:
                return chosen, "claude"
        except LLMError:
            pass
    return classify_query(query), "keywords"
