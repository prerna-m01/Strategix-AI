from typing import TypedDict

from sqlalchemy.orm import Session

from backend.app.agents.tools import (
    AnalyticsToolResult,
    ForecastToolResult,
    KnowledgeToolResult,
)


class AgentState(TypedDict, total=False):
    query: str
    db: Session
    active_specialists: set[str]
    analytics_result: AnalyticsToolResult | None
    forecast_result: ForecastToolResult | None
    knowledge_result: KnowledgeToolResult | None
    status: str  # "answered" | "insufficient_evidence"
    final_answer: str | None
    citations: list[dict]
    message: str
    # Which writer produced final_answer (Claude, or the template fallback).
    synthesis_provider: str
