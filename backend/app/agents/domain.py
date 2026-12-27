"""Domain specialists: finance, marketing, operations and risk, and the
strategy step that combines them.

Each reads existing read-only services (never SQL of its own) and returns
facts plus rule-based recommendations for its own area. Like the tools in
tools.py, each catches its own failures.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from backend.app.core.currency import CURRENCY_CODES, format_money
from backend.app.repositories.client_repository import ClientRepository
from backend.app.services.alert_service import Alert, AlertService
from backend.app.services.analytics_service import AnalyticsService
from backend.app.services.campaign_metrics import (
    by_currency,
    finished,
    return_by_channel,
    return_per_spent,
    total,
)
from backend.app.services.recommendations import (
    Recommendation,
    alert_recommendations,
    channel_recommendations,
    prioritise,
)

MAX_EXAMPLES = 3
MAX_STRATEGY_RECOMMENDATIONS = 8


@dataclass
class DomainToolResult:
    status: str  # "ok" | "no_data" | "error"
    message: str
    facts: list[str] = field(default_factory=list)
    recommendations: list[Recommendation] = field(default_factory=list)


@dataclass
class StrategyResult:
    status: str  # "ok" | "no_data"
    message: str
    recommendations: list[Recommendation] = field(default_factory=list)


Findings = tuple[list[str], list[Recommendation]]


def _alerts(db: Session, *rules: str) -> list[Alert]:
    return [alert for alert in AlertService(db).get_alerts() if alert.rule in rules]


def _is_financial(metric_name: str, unit: str) -> bool:
    return unit in CURRENCY_CODES or "margin" in metric_name.lower()


def _finance(db: Session) -> Findings:
    """Data: latest department KPIs, client contracts and salaries."""
    service = AnalyticsService(db)
    facts = []

    kpis = [
        row
        for row in service.department_kpi_latest()
        if _is_financial(row["metric_name"], row["unit"])
    ]
    measures: dict[tuple, list[dict]] = {}
    for row in kpis:
        measures.setdefault((row["metric_name"], row["unit"], row["year"]), []).append(row)
    for (name, unit, year), rows in sorted(measures.items(), key=lambda item: (-item[0][2], item[0])):
        ranked = sorted(rows, key=lambda row: -row["metric_value"])
        if unit in CURRENCY_CODES:
            text = f"{name} in {year}: {format_money(total(rows, 'metric_value'), unit)} in total"
            detail = f"most from {ranked[0]['department_name']} ({format_money(ranked[0]['metric_value'], unit)})"
        else:
            text = f"{name} in {year}: highest in {ranked[0]['department_name']} ({ranked[0]['metric_value']:g}{unit})"
            detail = f"lowest in {ranked[-1]['department_name']} ({ranked[-1]['metric_value']:g}{unit})"
        facts.append(f"{text}, {detail}." if len(rows) > 1 else f"{text}.")

    contracts: dict[str, list[float]] = {}
    for client in ClientRepository(db).get_all():
        if client.status == "active":
            contracts.setdefault(client.currency, []).append(float(client.annual_contract_value))
    for currency, values in sorted(contracts.items()):
        facts.append(
            f"Active client contracts are worth {format_money(sum(values), currency)} a year "
            f"({len(values)} client(s))."
        )

    salaries = service.average_salary_by_department()
    for currency, rows in by_currency(salaries).items():
        # Built from rounded averages, so large totals are given in thousands.
        payroll = sum(row["average_salary"] * row["employee_count"] for row in rows)
        payroll = round(payroll, -3 if payroll >= 100_000 else 0)
        facts.append(f"Yearly salaries add up to about {format_money(payroll, currency)}.")

    names = {f"{row['metric_name']}, {row['department_name']}" for row in kpis}
    falling = [alert for alert in _alerts(db, "kpi_falling") if alert.title in names]
    return facts, alert_recommendations(falling)


def _marketing(db: Session) -> Findings:
    """Data: campaign budgets and revenue per channel."""
    campaigns = AnalyticsService(db).campaign_budget_vs_revenue()
    facts = []
    for currency, rows in by_currency(campaigns).items():
        done = finished(rows)
        facts.append(
            f"{len(rows)} campaign(s) in {currency}, {len(done)} finished: spent "
            f"{format_money(total(rows, 'budget'), currency)}, earned "
            f"{format_money(total(rows, 'revenue_generated'), currency)} so far."
        )
        ratio = return_per_spent(rows)
        if ratio is None:
            continue
        losing = sum(1 for row in done if row["net_return"] < 0)
        facts.append(
            f"Finished campaigns earned {ratio:.2f} {currency} for every 1 {currency} spent; "
            f"{losing} of {len(done)} earned less than they cost."
        )
        facts.append(
            "Return per 1 spent by channel: "
            + ", ".join(f"{name} {value:.2f}" for name, value in return_by_channel(rows))
            + "."
        )
    return facts, [
        *channel_recommendations(campaigns),
        *alert_recommendations(_alerts(db, "negative_roi")),
    ]


def _operations(db: Session) -> Findings:
    """Data: headcount per department and projects per stage."""
    service = AnalyticsService(db)
    headcount = sorted(service.headcount_by_department(), key=lambda row: -row["employee_count"])
    projects = {row["status"]: row["project_count"] for row in service.project_counts_by_status()}
    facts = []
    if headcount:
        largest = headcount[0]
        facts.append(
            f"{total(headcount, 'employee_count'):,} employee(s) in {len(headcount)} department(s); "
            f"the largest is {largest['department_name']} with {largest['employee_count']:,}."
        )
    if projects:
        stages = ", ".join(f"{count} {status.replace('_', ' ')}" for status, count in projects.items())
        facts.append(f"{sum(projects.values()):,} project(s) by stage: {stages}.")

    recommendations = alert_recommendations(_alerts(db, "empty_department"))
    if on_hold := projects.get("on_hold"):
        recommendations.append(
            Recommendation(
                "Medium",
                f"Decide whether to restart or close the projects on hold ({on_hold}).",
                f"They are {on_hold / sum(projects.values()):.0%} of all projects.",
            )
        )
    return facts, recommendations


def _risk(db: Session) -> Findings:
    """Data: the alert rules, over every business record."""
    alerts = AlertService(db).get_alerts()
    groups: dict[str, list[Alert]] = {}
    for alert in alerts:
        groups.setdefault(alert.rule_title, []).append(alert)
    facts = [
        f"{title} ({len(items)}, {items[0].kind}): "
        + " ".join(f"{alert.title}: {alert.detail}" for alert in items[:MAX_EXAMPLES])
        for title, items in groups.items()
    ]
    if not facts and _has_records(db):
        facts.append("No alert rule matched the current records.")
    return facts, alert_recommendations(alerts)


def _has_records(db: Session) -> bool:
    service = AnalyticsService(db)
    return bool(
        service.headcount_by_department()
        or service.campaign_budget_vs_revenue()
        or ClientRepository(db).get_all()
    )


DOMAIN_TOOLS: dict[str, Callable[[Session], Findings]] = {
    "finance": _finance,
    "marketing": _marketing,
    "operations": _operations,
    "risk": _risk,
}


def run_domain_tool(name: str, db: Session) -> DomainToolResult:
    try:
        facts, recommendations = DOMAIN_TOOLS[name](db)
    except Exception as error:  # noqa: BLE001
        return DomainToolResult("error", f"The {name} lookup failed: {error}")
    if not facts:
        return DomainToolResult("no_data", f"No {name} records exist in the database.")
    return DomainToolResult(
        "ok",
        f"Found {len(facts)} fact(s) and {len(recommendations)} recommendation(s).",
        facts,
        recommendations,
    )


def run_strategy_step(results: dict[str, DomainToolResult]) -> StrategyResult:
    """Combines the specialists' recommendations into one list, the most
    important first and each one once. Adds nothing of its own."""
    usable = {name: result for name, result in results.items() if result.status == "ok"}
    if not usable:
        return StrategyResult("no_data", "No specialist found anything to build on.")
    combined = prioritise(
        [item for result in usable.values() for item in result.recommendations]
    )
    kept = combined[:MAX_STRATEGY_RECOMMENDATIONS]
    message = f"Combined {', '.join(usable)} into {len(kept)} prioritised recommendation(s)."
    if len(combined) > len(kept):
        message += f" {len(combined) - len(kept)} less important one(s) were left out."
    return StrategyResult("ok", message, kept)
