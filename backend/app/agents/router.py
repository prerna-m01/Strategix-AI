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
