"""One test per alert rule, on fixture data, plus the endpoint."""
from datetime import date, timedelta
from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.app.auth.jwt import create_access_token
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.user import User
from backend.app.services.alert_service import (
    contracts_ending_soon,
    departments_without_employees,
    falling_kpis,
    negative_roi_campaigns,
)

TODAY = date(2026, 1, 1)


def _campaign(id, status, budget, revenue):
    return {
        "campaign_id": id, "campaign_name": f"Campaign {id}", "status": status, "currency": "EUR",
        "budget": budget, "revenue_generated": revenue, "net_return": revenue - budget,
        "roi_percent": (revenue - budget) / budget * 100 if budget else None,
    }


def test_negative_roi_flags_finished_losing_campaigns_worst_first():
    alerts = negative_roi_campaigns([
        _campaign(1, "completed", 100, 90),
        _campaign(2, "completed", 100, 20),
        _campaign(3, "completed", 100, 100),  # broke even
        _campaign(4, "active", 100, 10),  # revenue still coming in
        _campaign(5, "completed", 0, 0),  # ROI undefined
    ])

    assert [(a.entity, a.entity_id, a.severity) for a in alerts] == [
        ("campaigns", 2, "high"), ("campaigns", 1, "medium"),
    ]
    assert alerts[0].detail == "Earned 20 EUR on a budget of 100 EUR (ROI -80.0%)."


def _client(id, ends_in, status="active"):
    return SimpleNamespace(
        id=id, client_name=f"Client {id}", status=status, annual_contract_value=5000, currency="USD",
        contract_end_date=None if ends_in is None else TODAY + timedelta(days=ends_in),
    )


def test_contracts_ending_within_90_days_soonest_first():
    alerts = contracts_ending_soon(
        [
            _client(1, 90), _client(2, 91), _client(3, 0), _client(4, -1),
            _client(5, None), _client(6, 10, status="inactive"), _client(7, 1),
        ],
        TODAY,
    )

    assert [(a.entity_id, a.severity) for a in alerts] == [(3, "high"), (7, "high"), (1, "medium")]
    assert "ends today (2026-01-01)" in alerts[0].detail
    assert "in 1 day (" in alerts[1].detail
    assert {a.kind for a in alerts} == {"opportunity"}


def _kpi(id, year, value, metric="Revenue", department=1, unit="USD"):
    return SimpleNamespace(
        kpi_id=id, year=year, metric_value=value, metric_name=metric, unit=unit,
        department_id=department, department_name=f"Team {department}",
    )


def test_falling_kpis_compare_the_latest_year_with_the_one_before():
    alerts = falling_kpis([
        _kpi(1, 2023, 100), _kpi(2, 2024, 200), _kpi(3, 2025, 150),  # fell 25%
        _kpi(4, 2024, 100, "Margin"), _kpi(5, 2025, 97.5, "Margin"),  # fell 2.5%
        _kpi(6, 2024, 100, department=2), _kpi(7, 2025, 100, department=2),  # flat
        _kpi(8, 2022, 900, department=3), _kpi(9, 2025, 1, department=3),  # not consecutive
        _kpi(10, 2023, 9, department=4), _kpi(11, 2024, 5, department=4), _kpi(12, 2025, 6, department=4),
    ])

    assert [(a.entity_id, a.severity) for a in alerts] == [(3, "high"), (5, "medium")]
    assert alerts[0].title == "Revenue, Team 1"
    assert alerts[0].detail == "Fell from 200 USD to 150 USD between 2024 and 2025."


def test_large_kpi_values_are_written_in_full():
    [alert] = falling_kpis([_kpi(1, 2024, 53_300_000), _kpi(2, 2025, 51_250_000)])
    assert "from 53,300,000 USD to 51,250,000 USD" in alert.detail


def test_departments_without_employees():
    rows = [
        {"department_id": 1, "department_name": "Sales", "company_name": "Acme", "employee_count": 3},
        {"department_id": 2, "department_name": "Legal", "company_name": "Acme", "employee_count": 0},
    ]
    [alert] = departments_without_employees(rows)
    assert (alert.entity, alert.entity_id, alert.title) == ("departments", 2, "Legal")


def test_alerts_endpoint_reads_the_database(sqlite_db):
    company = Company(name="Acme", industry="i", headquarters="h", ceo="c")
    sqlite_db.add_all([
        company,
        User(full_name="V", email="v@example.com", hashed_password="x", role="Viewer", is_active=True),
    ])
    sqlite_db.flush()
    sqlite_db.add(Department(name="Legal", description="", company_id=company.id))
    sqlite_db.commit()

    app.dependency_overrides[get_db] = lambda: sqlite_db
    try:
        response = TestClient(app).get(
            "/api/v1/analytics/alerts",
            headers={"Authorization": f"Bearer {create_access_token({'sub': 'v@example.com'})}"},
        )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    assert [(a["rule"], a["kind"], a["title"]) for a in response.json()] == [
        ("empty_department", "risk", "Legal"),
    ]
