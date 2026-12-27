from dataclasses import asdict, dataclass

from sqlalchemy.orm import Session

from backend.app.ml.pipeline import run_campaign_revenue_baseline
from backend.app.rag.pipeline import build_knowledge_base, run_rag_query
from backend.app.services.analytics_service import AnalyticsService


@dataclass
class AnalyticsToolResult:
    status: str  # "ok" | "error"
    campaign_performance: list[dict]
    department_kpis: list[dict]
    message: str


def run_analytics_tool(db: Session) -> AnalyticsToolResult:
    """Read-only wrapper around the existing AnalyticsService. No SQL
    or business-metric arithmetic is duplicated here -- this only
    calls the existing service and reshapes its result into a tool
    schema, catching any failure explicitly rather than letting it
    crash the graph."""
    try:
        service = AnalyticsService(db)
        campaign_performance = service.campaign_budget_vs_revenue()
        department_kpis = service.department_kpi_latest()
    except Exception as error:  # noqa: BLE001
        return AnalyticsToolResult(
            status="error",
            campaign_performance=[],
            department_kpis=[],
            message=f"Analytics lookup failed: {error}",
        )

    return AnalyticsToolResult(
        status="ok",
        campaign_performance=campaign_performance,
        department_kpis=department_kpis,
        message=(
            f"Retrieved {len(campaign_performance)} campaign record(s) "
            f"and {len(department_kpis)} department KPI(s)."
        ),
    )


@dataclass
class ForecastToolResult:
    status: str  # "trained" | "insufficient_data" | "error"
    row_count: int
    minimum_required: int
    message: str
    metrics: dict | None
    baseline_metrics: dict | None = None
    beats_baseline: bool = False
    drivers: list | None = None


def run_forecast_tool(db: Session) -> ForecastToolResult:
    """Read-only wrapper around the campaign revenue model pipeline. No
    model is trained differently here; an insufficient_data result is
    passed through as-is rather than reinterpreted as a prediction."""
    try:
        result = run_campaign_revenue_baseline(db)
    except Exception as error:  # noqa: BLE001
        return ForecastToolResult(
            status="error",
            row_count=0,
            minimum_required=0,
            message=f"Forecast lookup failed: {error}",
            metrics=None,
        )

    return ForecastToolResult(
        status=result.status,
        row_count=result.row_count,
        minimum_required=result.minimum_required,
        message=result.message,
        metrics=asdict(result.metrics) if result.metrics else None,
        baseline_metrics=asdict(result.baseline_metrics) if result.baseline_metrics else None,
        beats_baseline=result.beats_baseline,
        drivers=result.model.drivers if result.model else None,
    )


@dataclass
class KnowledgeToolResult:
    status: str  # "answered" | "no_context" | "empty_knowledge_base" | "error"
    answer: str | None
    citations: list[dict]
    message: str


def run_knowledge_tool(query: str, db: Session | None = None) -> KnowledgeToolResult:
    """Read-only wrapper around the existing RAG pipeline. Retrieval
    and generation logic are not duplicated here; a no_context or
    empty_knowledge_base result is passed through as-is rather than
    the tool inventing an answer of its own."""
    try:
        if db is None:
            result = run_rag_query(query)
        else:
            result = run_rag_query(query, build_knowledge_base(db=db))
    except Exception as error:  # noqa: BLE001
        return KnowledgeToolResult(
            status="error",
            answer=None,
            citations=[],
            message=f"Knowledge lookup failed: {error}",
        )

    return KnowledgeToolResult(
        status=result.status,
        answer=result.answer,
        citations=[asdict(citation) for citation in result.citations],
        message=result.message,
    )
