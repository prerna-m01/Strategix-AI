"""The report states the same figures as the dashboard's endpoints."""
from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.app.auth.jwt import create_access_token
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.project import Project
from backend.app.models.user import User
from backend.app.services.alert_service import Alert
from backend.app.services.executive_report import build_executive_report
from backend.app.services.recommendations import (
    Recommendation,
    alert_recommendations,
    channel_recommendations,
    prioritise,
)

TODAY = date(2026, 1, 1)


@pytest.fixture
def business(sqlite_db):
    company = Company(name="Acme | Sons", industry="i", headquarters="h", ceo="c")
    sqlite_db.add_all([
        company,
        User(full_name="V", email="v@example.com", hashed_password="x", role="Viewer", is_active=True),
    ])
    sqlite_db.flush()
    team = Department(name="Sales", description="", company_id=company.id)
    client = Client(
        client_id="C1", company_id=company.id, client_name="Harbor", industry="Retail",
        contact_person="p", email="p@example.com", location="l", contract_start_date=date(2024, 1, 1),
        contract_end_date=date(2026, 1, 15), annual_contract_value=5000,
    )
    sqlite_db.add_all([team, client])
    sqlite_db.flush()
    project = Project(
        project_id="P1", company_id=company.id, client_id=client.id, project_name="Rebrand",
        project_type="t", status="active", start_date=date(2024, 1, 1), budget=1,
    )
    sqlite_db.add(project)
    sqlite_db.flush()
    for code, channel, status, currency, budget, revenue in (
        ("1", "Email", "completed", "USD", 1000, 3000),
        ("2", "TV", "completed", "USD", 2000, 500),
        ("3", "Email", "active", "USD", 700, 100),
        ("4", "TV", "planned", "USD", 9000, 0),
        ("5", "Email", "completed", "EUR", 400, 600),
    ):
        sqlite_db.add(
            Campaign(
                campaign_id=code, project_id=project.id, campaign_name=f"Campaign {code}",
                campaign_type=channel, status=status, start_date=date(2024, 1, 1),
                budget=budget, revenue_generated=revenue, currency=currency,
            )
        )
    for year, value in ((2024, 200), (2025, 150)):
        sqlite_db.add(
            BusinessKPI(metric_name="Revenue", metric_value=value, unit="USD", year=year, department_id=team.id)
        )
    sqlite_db.commit()
    return sqlite_db


def test_report_covers_every_section_with_matching_figures(business):
    report = build_executive_report(business, TODAY)

    assert report.startswith("# Executive report: Acme \\| Sons\n")
    assert "| Teams | 1 |" in report
    assert "| Clients | 1 |" in report
    assert "| Campaigns | 5 |" in report
    # Every campaign counts towards the totals, as on the summary cards.
    assert "| Spent on campaigns | 12,700 USD + 400 EUR |" in report
    assert "| Earned from campaigns | 3,600 USD + 600 EUR |" in report
    # Finished campaigns only: 3,500 / 3,000 USD and 600 / 400 EUR.
    assert "1.17 USD · 1.50 EUR" in report
    # Per channel without the planned campaign, as in the chart.
    # 82.35 is shown as 82.3 there too (rounded to two places, then one).
    assert "| Email | 2 | 1,700 | 3,100 | 82.3% |" in report
    assert "| TV | 1 | 2,000 | 500 | -75.0% |" in report
    assert "| Sales: Revenue | 2025 | 150 USD |" in report
    assert "### Contracts to renew in the next 90 days (1, opportunity)" in report
    assert "ends in 14 days" in report
    assert "1. **High:** Cut or rework spending on TV." in report
    assert "Start renewal talks with Harbor." in report


def test_report_on_an_empty_database(sqlite_db):
    report = build_executive_report(sqlite_db, TODAY)
    assert "| Campaigns | 0 |" in report
    assert "Nothing needs attention right now." in report
    assert "No rule matched the current data." in report


def test_report_downloads_as_markdown_and_matches_the_dashboard_api(business):
    app.dependency_overrides[get_db] = lambda: business
    headers = {"Authorization": f"Bearer {create_access_token({'sub': 'v@example.com'})}"}
    try:
        api = TestClient(app)
        response = api.get("/api/v1/analytics/executive-report", headers=headers)
        campaigns = api.get("/api/v1/analytics/campaign-budget-vs-revenue", headers=headers).json()
        alerts = api.get("/api/v1/analytics/alerts", headers=headers).json()
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert "executive-report-" in response.headers["content-disposition"]
    spent = sum(row["budget"] for row in campaigns if row["currency"] == "USD")
    assert f"{spent:,.0f} USD" in response.text
    assert alerts
    for alert in alerts:
        assert alert["title"] in response.text


def test_channel_advice_names_the_losers_and_the_best():
    def row(channel, budget, revenue):
        return {
            "campaign_type": channel, "status": "completed", "currency": "USD",
            "budget": budget, "revenue_generated": revenue,
        }

    advice = channel_recommendations([row("Email", 100, 300), row("TV", 100, 40), row("Search", 100, 120)])
    assert [(item.priority, item.action) for item in advice] == [
        ("High", "Cut or rework spending on TV."),
        ("Medium", "Give Email a larger share of the campaign budget."),
    ]


def test_alert_advice_is_grouped_and_prioritised():
    def alert(rule, severity, title):
        return Alert(rule, rule, "risk", severity, title, f"{title} detail.", "campaigns", 1)

    advice = prioritise(alert_recommendations([
        alert("empty_department", "low", "Legal"),
        alert("negative_roi", "high", "Worst"),
        alert("negative_roi", "medium", "Bad"),
        *[alert("kpi_falling", "high", f"KPI {number}") for number in range(5)],
    ]))
    assert [item.priority for item in advice] == ["High", "High", "High", "Medium", "Low"]
    assert "(2), starting with Worst" in advice[3].action


def test_prioritise_drops_repeats():
    item = Recommendation("Low", "a", "b")
    assert prioritise([item, Recommendation("High", "c", "d"), item]) == [
        Recommendation("High", "c", "d"), item,
    ]
