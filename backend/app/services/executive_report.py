"""The executive report: the Overview page as one Markdown document.

Every figure comes from the same services as the dashboard and follows
the same rules (see campaign_metrics), so the two always agree.
"""

from datetime import date

from sqlalchemy.orm import Session

from backend.app.core.currency import format_money
from backend.app.repositories.company_repository import CompanyRepository
from backend.app.services.alert_service import Alert, AlertService
from backend.app.services.analytics_service import AnalyticsService
from backend.app.services.campaign_metrics import (
    by_currency,
    return_per_spent,
    total,
    totals_by_channel,
)
from backend.app.services.recommendations import (
    alert_recommendations,
    channel_recommendations,
    prioritise,
)

MAX_ALERTS_PER_RULE = 5


def _text(value) -> str:
    """Record names are free text: keep them from being read as markup."""
    text = " ".join(str(value).split())
    for character in "\\`*_[]<>|#":
        text = text.replace(character, "\\" + character)
    return text


def _table(header: list[str], rows: list[list]) -> list[str]:
    """The first column is text; the others are figures, right-aligned."""
    return [
        "| " + " | ".join(header) + " |",
        "|---" + "|---:" * (len(header) - 1) + "|",
        *("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows),
        "",
    ]


def _key_figures(service: AnalyticsService, campaigns: list[dict]) -> list[str]:
    headcount = service.headcount_by_department()
    groups = by_currency(campaigns)

    def money(field: str) -> str:
        return " + ".join(
            format_money(total(rows, field), currency) for currency, rows in groups.items()
        ) or "0"

    returns = [
        f"{ratio:.2f} {currency}"
        for currency, rows in groups.items()
        if (ratio := return_per_spent(rows)) is not None
    ]
    return _table(
        ["Figure", "Value"],
        [
            ["People", f"{sum(row['employee_count'] for row in headcount):,}"],
            ["Teams", f"{len(headcount):,}"],
            ["Clients", f"{len(service.client_project_summary()):,}"],
            ["Projects", f"{sum(row['project_count'] for row in service.project_counts_by_status()):,}"],
            ["Campaigns", f"{len(campaigns):,}"],
            ["Spent on campaigns", money("budget")],
            ["Earned from campaigns", money("revenue_generated")],
            ["Return per 1 spent (finished campaigns)", " · ".join(returns) or "Needs finished campaigns"],
        ],
    )


def _campaign_performance(campaigns: list[dict]) -> list[str]:
    lines = []
    for currency, rows in by_currency(campaigns).items():
        channels = totals_by_channel(rows)
        if channels:
            lines += _table(
                ["Channel", "Campaigns", f"Spent ({currency})", f"Earned ({currency})", "ROI"],
                [
                    [
                        _text(row["campaign_type"]),
                        f"{row['campaigns']:,}",
                        f"{row['budget']:,.0f}",
                        f"{row['revenue_generated']:,.0f}",
                        "N/A" if row["roi_percent"] is None else f"{row['roi_percent']:.1f}%",
                    ]
                    for row in channels
                ],
            )
    if not lines:
        return ["No running or finished campaigns yet.", ""]
    return ["Campaigns that have not started are left out.", "", *lines]


def _department_results(kpis: list[dict]) -> list[str]:
    if not kpis:
        return ["No yearly results have been recorded yet.", ""]
    rows = sorted(kpis, key=lambda row: (row["department_name"], row["metric_name"]))
    return _table(
        ["Department and measure", "Year", "Value"],
        [
            [
                f"{_text(row['department_name'])}: {_text(row['metric_name'])}",
                row["year"],
                f"{row['metric_value']:,.2f}".rstrip("0").rstrip(".") + f" {_text(row['unit'])}",
            ]
            for row in rows
        ],
    )


def _alerts(alerts: list[Alert]) -> list[str]:
    if not alerts:
        return ["Nothing needs attention right now.", ""]
    groups: dict[str, list[Alert]] = {}
    for alert in alerts:
        groups.setdefault(alert.rule_title, []).append(alert)

    lines = []
    for title, items in groups.items():
        lines += [f"### {title} ({len(items)}, {items[0].kind})", ""]
        lines += [
            f"- **{_text(alert.title)}** ({alert.severity}): {_text(alert.detail)}"
            for alert in items[:MAX_ALERTS_PER_RULE]
        ]
        if len(items) > MAX_ALERTS_PER_RULE:
            lines.append(f"- …and {len(items) - MAX_ALERTS_PER_RULE} more on the Overview page.")
        lines.append("")
    return lines


def build_executive_report(db: Session, today: date) -> str:
    service = AnalyticsService(db)
    campaigns = service.campaign_budget_vs_revenue()
    alerts = AlertService(db, today).get_alerts()
    recommendations = prioritise(
        [*channel_recommendations(campaigns), *alert_recommendations(alerts)]
    )
    companies = ", ".join(_text(company.name) for company in CompanyRepository(db).get_all())

    lines = [
        f"# Executive report: {companies or 'no company recorded'}",
        "",
        f"Generated on {today} from the records in the dashboard.",
        "",
        "## Key figures",
        "",
        *_key_figures(service, campaigns),
        "## Campaign performance",
        "",
        *_campaign_performance(campaigns),
        "## Latest department results",
        "",
        *_department_results(service.department_kpi_latest()),
        "## Alerts",
        "",
        *_alerts(alerts),
        "## Recommendations",
        "",
        "Fixed rules applied to the figures above, most important first.",
        "",
        *(
            f"{number}. **{item.priority}:** {_text(item.action)} {_text(item.reason)}"
            for number, item in enumerate(recommendations, start=1)
        ),
    ]
    if not recommendations:
        lines.append("No rule matched the current data.")
    return "\n".join(lines).rstrip() + "\n"
