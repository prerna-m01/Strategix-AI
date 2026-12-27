from typing import TypedDict

from sqlalchemy.orm import Session

from backend.app.agents.domain import DomainToolResult, StrategyResult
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
    finance_result: DomainToolResult | None
    marketing_result: DomainToolResult | None
    operations_result: DomainToolResult | None
    risk_result: DomainToolResult | None
    strategy_result: StrategyResult | None
    status: str  # "answered" | "insufficient_evidence"
    final_answer: str | None
    citations: list[dict]
    message: str
    # Which writer produced final_answer (Claude, or the template fallback).
    synthesis_provider: str
