"""Rule-based risk and opportunity alerts over the business records.

Each rule is a plain function over rows, so it can be tested without a
database; AlertService only fetches the rows. Read-only.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from backend.app.core.currency import format_money
from backend.app.repositories.analytics_repository import AnalyticsRepository
from backend.app.repositories.client_repository import ClientRepository
from backend.app.services.analytics_service import AnalyticsService

CONTRACT_WINDOW_DAYS = 90
URGENT_CONTRACT_DAYS = 30
SEVERE_LOSS_ROI = -50
SEVERE_KPI_DROP_PERCENT = 10


@dataclass(frozen=True)
class Alert:
    rule: str
    rule_title: str
    kind: str  # "risk" | "opportunity"
    severity: str  # "high" | "medium" | "low"
    title: str
    detail: str
    # Where the underlying record is: a tab of the Company records page
    # and the record's id there.
    entity: str  # "campaigns" | "clients" | "kpis" | "departments"
    entity_id: int


def negative_roi_campaigns(campaigns: list[dict]) -> list[Alert]:
    """Finished campaigns that earned less than they cost, worst ROI
    first. Running ones are left out: their revenue is still coming in."""
    losing = sorted(
        (
            row
            for row in campaigns
            if row["status"] == "completed"
            and row["roi_percent"] is not None
            and row["roi_percent"] < 0
        ),
        key=lambda row: row["roi_percent"],
    )
    return [
        Alert(
            rule="negative_roi",
            rule_title="Finished campaigns that lost money",
            kind="risk",
            severity="high" if row["roi_percent"] <= SEVERE_LOSS_ROI else "medium",
            title=row["campaign_name"],
            detail=(
                f"Earned {format_money(row['revenue_generated'], row['currency'])} on a budget of "
                f"{format_money(row['budget'], row['currency'])} (ROI {row['roi_percent']:.1f}%)."
            ),
            entity="campaigns",
            entity_id=row["campaign_id"],
        )
        for row in losing
    ]


def contracts_ending_soon(clients, today: date) -> list[Alert]:
    """Current clients whose contract ends within 90 days, soonest first:
    a chance to renew before the income is lost."""
    ending = sorted(
        (
            client
            for client in clients
            if client.status != "inactive"
            and client.contract_end_date is not None
            and 0 <= (client.contract_end_date - today).days <= CONTRACT_WINDOW_DAYS
        ),
        key=lambda client: client.contract_end_date,
    )
    alerts = []
    for client in ending:
        days = (client.contract_end_date - today).days
        when = "today" if days == 0 else f"in {days} day{'s' if days != 1 else ''}"
        alerts.append(
            Alert(
                rule="contract_ending",
                rule_title=f"Contracts to renew in the next {CONTRACT_WINDOW_DAYS} days",
                kind="opportunity",
                severity="high" if days <= URGENT_CONTRACT_DAYS else "medium",
                title=client.client_name,
                detail=(
                    f"Contract worth {format_money(client.annual_contract_value, client.currency)} "
                    f"a year ends {when} ({client.contract_end_date})."
                ),
                entity="clients",
                entity_id=client.id,
            )
        )
    return alerts


def _number(value: float) -> str:
    """53300000.0 -> "53,300,000"; 84.35 -> "84.35"."""
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def falling_kpis(history) -> list[Alert]:
    """KPIs whose latest year is below the year before it, largest
    relative fall first. A gap in the years is not compared across."""
    series: dict[tuple, dict] = {}
    for row in history:
        series.setdefault((row.department_id, row.metric_name, row.unit), {})[row.year] = row

    falls = []
    for years in series.values():
        latest = years[max(years)]
        previous = years.get(latest.year - 1)
        if previous is None or latest.metric_value >= previous.metric_value:
            continue
        base = abs(previous.metric_value)
        drop = (previous.metric_value - latest.metric_value) / base * 100 if base else 100.0
        falls.append((drop, latest, previous))

    return [
        Alert(
            rule="kpi_falling",
            rule_title="Yearly results that went down",
            kind="risk",
            severity="high" if drop >= SEVERE_KPI_DROP_PERCENT else "medium",
            title=f"{latest.metric_name}, {latest.department_name}",
            detail=(
                f"Fell from {_number(previous.metric_value)} to {_number(latest.metric_value)} {latest.unit} "
                f"between {previous.year} and {latest.year}."
            ),
            entity="kpis",
            entity_id=latest.kpi_id,
        )
        for drop, latest, previous in sorted(falls, key=lambda item: -item[0])
    ]


def departments_without_employees(headcount: list[dict]) -> list[Alert]:
    return [
        Alert(
            rule="empty_department",
            rule_title="Departments with no employees recorded",
            kind="risk",
            severity="low",
            title=row["department_name"],
            detail=f"No employees are recorded for this department of {row['company_name']}.",
            entity="departments",
            entity_id=row["department_id"],
        )
        for row in headcount
        if row["employee_count"] == 0
    ]


class AlertService:
    def __init__(self, db: Session, today: date | None = None):
        self.db = db
        self.today = today or datetime.now(UTC).date()

    def get_alerts(self) -> list[Alert]:
        analytics = AnalyticsService(self.db)
        return [
            *contracts_ending_soon(ClientRepository(self.db).get_all(), self.today),
            *falling_kpis(AnalyticsRepository(self.db).department_kpi_history()),
            *negative_roi_campaigns(analytics.campaign_budget_vs_revenue()),
            *departments_without_employees(analytics.headcount_by_department()),
        ]
