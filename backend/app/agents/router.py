import re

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
    "documentation",
    "architecture",
    "overview",
    "strategix ai",
    "roadmap",
)

FINANCE_KEYWORDS = (
    "finance",
    "financial",
    "margin",
    "profit",
    "profitability",
    "payroll",
    "contract value",
)

MARKETING_KEYWORDS = (
    "marketing",
    "channel",
    "advertising",
)

OPERATIONS_KEYWORDS = (
    "operations",
    "operational",
    "staffing",
    "workforce",
    "on hold",
)

RISK_KEYWORDS = (
    "risk",
    "risky",
    "riskiest",
    "alert",
    "warning",
    "threat",
    "opportunity",
    "opportunities",
    "renew",
    "renewal",
)

STRATEGY_KEYWORDS = (
    "strategy",
    "strategies",
    "strategic",
    "priority",
    "priorities",
    "prioritise",
    "prioritize",
    "recommend",
    "recommendation",
    "next step",
    "what should we do",
    "what should we focus on",
)

# Openers that almost every question starts with. They only point to the
# knowledge specialist when nothing more specific matched, so "What is the
# forecast?" goes to forecast alone.
GENERIC_KNOWLEDGE_KEYWORDS = (
    "what is",
    "explain",
    "describe",
)

DOMAINS = ("finance", "marketing", "operations", "risk")
SPECIALISTS = ("analytics", "forecast", "knowledge", *DOMAINS, "strategy")


def _keyword_pattern(keywords: tuple[str, ...]) -> re.Pattern[str]:
    """Whole words only, so "roi" no longer matches inside "heroic" or
    "android". Common endings are still allowed: "campaigns", "costs",
    "forecasting", "spending"."""
    alternatives = "|".join(re.escape(keyword) for keyword in keywords)
    return re.compile(rf"\b(?:{alternatives})(?:s|es|ed|ing)?\b")


_ANALYTICS = _keyword_pattern(ANALYTICS_KEYWORDS)
_FORECAST = _keyword_pattern(FORECAST_KEYWORDS)
_KNOWLEDGE = _keyword_pattern(KNOWLEDGE_KEYWORDS)
_DOMAIN_PATTERNS = {
    "finance": _keyword_pattern(FINANCE_KEYWORDS),
    "marketing": _keyword_pattern(MARKETING_KEYWORDS),
    "operations": _keyword_pattern(OPERATIONS_KEYWORDS),
    "risk": _keyword_pattern(RISK_KEYWORDS),
    "strategy": _keyword_pattern(STRATEGY_KEYWORDS),
}
_GENERIC_KNOWLEDGE = _keyword_pattern(GENERIC_KNOWLEDGE_KEYWORDS)


def _with_strategy(chosen: set[str]) -> set[str]:
    """A strategy question needs every domain's findings, and any domain's
    findings end in the strategy step that ranks them."""
    if "strategy" in chosen:
        return chosen | set(DOMAINS)
    if chosen & set(DOMAINS):
        return chosen | {"strategy"}
    return chosen


def classify_query(query: str) -> set[str]:
    """Deterministic keyword routing: decides which specialist nodes a
    query actually needs, rather than every question paying the cost
    of every data source. If nothing matches, only the knowledge
    specialist runs: it searches the business records and documentation
    and is the one specialist that can tell a question it has no answer
    to. The others would return their figures whatever was asked, and an
    unsupported question would look answered."""
    lowered = query.lower()
    active = set()

    if _ANALYTICS.search(lowered):
        active.add("analytics")
    if _FORECAST.search(lowered):
        active.add("forecast")
    active.update(name for name, pattern in _DOMAIN_PATTERNS.items() if pattern.search(lowered))
    if _KNOWLEDGE.search(lowered) or (
        not active and _GENERIC_KNOWLEDGE.search(lowered)
    ):
        active.add("knowledge")

    return _with_strategy(active) if active else {"knowledge"}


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
    "finance: revenue, margins, contract values and payroll. marketing: return per "
    "campaign channel. operations: staffing and project stages. risk: alerts such as "
    "losing campaigns, contracts ending soon and falling results. strategy: "
    "prioritised next steps for the whole business. "
    "Pick every specialist the question needs, and only those. Pick none if the "
    "question is not about this company or this dashboard."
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
                return _with_strategy(chosen), "claude"
        except LLMError:
            pass
    return classify_query(query), "keywords"
