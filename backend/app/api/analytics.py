from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from backend.app.auth.dependencies import get_current_user
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.analytics import (
    AlertResponse,
    AverageSalaryByDepartmentResponse,
    CampaignBudgetVsRevenueResponse,
    ClientProjectSummaryResponse,
    DepartmentKPIResponse,
    HeadcountByDepartmentResponse,
    KPIYearlyAggregateResponse,
    ProjectCountByCompanyResponse,
    ProjectCountByStatusResponse,
)
from backend.app.services.alert_service import AlertService
from backend.app.services.analytics_service import AnalyticsService
from backend.app.services.executive_report import build_executive_report

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


@router.get(
    "/headcount-by-department",
    response_model=list[HeadcountByDepartmentResponse],
)
def get_headcount_by_department(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AnalyticsService(db)

    return service.headcount_by_department()


@router.get(
    "/average-salary-by-department",
    response_model=list[AverageSalaryByDepartmentResponse],
)
def get_average_salary_by_department(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AnalyticsService(db)

    return service.average_salary_by_department()


@router.get(
    "/project-counts-by-status",
    response_model=list[ProjectCountByStatusResponse],
)
def get_project_counts_by_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AnalyticsService(db)

    return service.project_counts_by_status()


@router.get(
    "/project-counts-by-company",
    response_model=list[ProjectCountByCompanyResponse],
)
def get_project_counts_by_company(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AnalyticsService(db)

    return service.project_counts_by_company()


@router.get(
    "/campaign-budget-vs-revenue",
    response_model=list[CampaignBudgetVsRevenueResponse],
)
def get_campaign_budget_vs_revenue(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AnalyticsService(db)

    return service.campaign_budget_vs_revenue()


@router.get(
    "/client-project-summary",
    response_model=list[ClientProjectSummaryResponse],
)
def get_client_project_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AnalyticsService(db)

    return service.client_project_summary()


@router.get(
    "/department-kpi-latest",
    response_model=list[DepartmentKPIResponse],
)
def get_department_kpi_latest(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AnalyticsService(db)

    return service.department_kpi_latest()


@router.get(
    "/department-kpi-by-year",
    response_model=list[DepartmentKPIResponse],
)
def get_department_kpi_by_year(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AnalyticsService(db)

    return service.department_kpi_by_year()


@router.get(
    "/kpi-yearly-aggregates",
    response_model=list[KPIYearlyAggregateResponse],
)
def get_kpi_yearly_aggregates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AnalyticsService(db)

    return service.kpi_yearly_aggregates()


@router.get(
    "/alerts",
    response_model=list[AlertResponse],
)
def get_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Risks and opportunities found by fixed rules (see AlertService)."""
    return AlertService(db).get_alerts()


@router.get(
    "/executive-report",
    response_class=PlainTextResponse,
)
def download_executive_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """The Overview page as a Markdown file: key figures, campaign
    performance, alerts and recommendations."""
    today = datetime.now(UTC).date()
    return PlainTextResponse(
        build_executive_report(db, today),
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="executive-report-{today}.md"'
        },
    )
