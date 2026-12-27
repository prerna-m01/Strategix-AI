"""Creating and editing business records through the API."""
import pytest
from fastapi.testclient import TestClient

from backend.app.auth.jwt import create_access_token
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.user import User

HEADERS = {"Authorization": f"Bearer {create_access_token({'sub': 'a@example.com'})}"}


@pytest.fixture
def api(sqlite_db):
    sqlite_db.add_all([
        User(full_name="A", email="a@example.com", hashed_password="x", role="Admin", is_active=True),
        Company(id=1, name="Acme", industry="i", headquarters="h", ceo="c"),
        Company(id=2, name="Other", industry="i", headquarters="h", ceo="c"),
        Department(id=1, name="Sales", description=None, company_id=1),
    ])
    sqlite_db.commit()
    app.dependency_overrides[get_db] = lambda: sqlite_db
    try:
        yield TestClient(app, headers=HEADERS, raise_server_exceptions=False)
    finally:
        app.dependency_overrides.pop(get_db, None)


CLIENT = {
    "client_id": "C1", "company_id": 1, "client_name": "Harbor", "industry": "Retail",
    "contact_person": "P", "email": "p@example.com", "location": "Paris",
    "contract_start_date": "2025-01-01", "contract_end_date": None,
    "annual_contract_value": "5000.50", "currency": "eur", "status": "active",
}
PROJECT = {
    "project_id": "P1", "company_id": 1, "client_id": 1, "project_name": "Rebrand", "description": None,
    "project_type": "Brand", "status": "active", "start_date": "2025-01-01", "end_date": None,
    "budget": "100", "currency": "USD",
}
CAMPAIGN = {
    "campaign_id": "K1", "project_id": 1, "campaign_name": "Launch", "campaign_type": "Email",
    "status": "completed", "start_date": "2025-01-01", "end_date": None, "budget": "100",
    "revenue_generated": "150", "currency": "USD",
}
KPI = {"metric_name": "Revenue", "metric_value": 10, "unit": "USD", "year": 2025, "department_id": 1}
# In creation order: each one refers to those before it.
RECORDS = [("clients", CLIENT), ("projects", PROJECT), ("campaigns", CAMPAIGN), ("business-kpis", KPI)]


def _create_all(api):
    for path, body in RECORDS:
        response = api.post(f"/api/v1/{path}/", json=body)
        assert response.status_code == 200, response.text


def _errors(response):
    assert response.status_code == 422, response.text
    return {item["loc"][-1]: item["msg"] for item in response.json()["detail"]}


@pytest.mark.parametrize(
    ("path", "body", "change"),
    [
        ("clients", CLIENT, {"client_name": "Harbor Group", "contract_end_date": "2026-01-01"}),
        ("projects", PROJECT, {"budget": "250.75", "status": "completed"}),
        ("campaigns", CAMPAIGN, {"revenue_generated": "90.00", "currency": "GBP"}),
        ("business-kpis", KPI, {"metric_value": 12.5}),
    ],
)
def test_every_kind_of_record_can_be_edited(api, path, body, change):
    _create_all(api)
    response = api.put(f"/api/v1/{path}/1", json={**body, **change})

    assert response.status_code == 200, response.text
    [listed] = api.get(f"/api/v1/{path}/").json()
    assert listed == response.json()
    for field, value in change.items():
        assert listed[field] == value


def test_an_edit_shows_on_the_dashboard(api):
    _create_all(api)
    api.put("/api/v1/campaigns/1", json={**CAMPAIGN, "budget": "300", "revenue_generated": "60"})

    [row] = api.get("/api/v1/analytics/campaign-budget-vs-revenue").json()
    assert (row["budget"], row["net_return"]) == (300, -240)
    assert "negative_roi" in {alert["rule"] for alert in api.get("/api/v1/analytics/alerts").json()}


def test_codes_are_normalized(api):
    _create_all(api)
    assert api.get("/api/v1/clients/1").json()["currency"] == "EUR"


@pytest.mark.parametrize(
    ("path", "body", "change", "field"),
    [
        ("clients", CLIENT, {"client_name": "  "}, "client_name"),
        ("clients", CLIENT, {"email": "nobody"}, "email"),
        ("clients", CLIENT, {"company_id": 99}, "company_id"),
        ("clients", CLIENT, {"contract_end_date": "2024-12-31"}, "contract_end_date"),
        ("projects", PROJECT, {"budget": -1}, "budget"),
        ("projects", PROJECT, {"budget": "1000000000000"}, "budget"),
        ("projects", PROJECT, {"client_id": 99}, "client_id"),
        ("projects", PROJECT, {"company_id": 2}, "client_id"),
        ("projects", PROJECT, {"end_date": "2024-12-31"}, "end_date"),
        ("campaigns", CAMPAIGN, {"project_id": 99}, "project_id"),
        ("campaigns", CAMPAIGN, {"currency": "ABC"}, "currency"),
        ("campaigns", CAMPAIGN, {"campaign_name": "x" * 256}, "campaign_name"),
        ("business-kpis", KPI, {"department_id": 99}, "department_id"),
        ("business-kpis", KPI, {"year": 20255}, "year"),
    ],
)
def test_bad_values_are_reported_for_their_field(api, path, body, change, field):
    _create_all(api)
    assert field in _errors(api.put(f"/api/v1/{path}/1", json={**body, **change}))
    # The same checks guard creation (with codes that are still free).
    fresh = {key: f"{value}-new" for key, value in body.items() if key == f"{path[:-1]}_id"}
    if path == "clients":
        fresh["email"] = "new@example.com"
    if path == "business-kpis":
        fresh["metric_name"] = "Margin"
    assert field in _errors(api.post(f"/api/v1/{path}/", json={**body, **fresh, **change}))


@pytest.mark.parametrize(("path", "body"), RECORDS)
def test_duplicates_are_a_conflict_not_a_server_error(api, path, body):
    _create_all(api)
    response = api.post(f"/api/v1/{path}/", json=body)
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_an_edit_cannot_take_another_records_code(api):
    _create_all(api)
    api.post("/api/v1/campaigns/", json={**CAMPAIGN, "campaign_id": "K2"})
    assert api.put("/api/v1/campaigns/2", json=CAMPAIGN).status_code == 409


@pytest.mark.parametrize(("path", "body"), RECORDS)
def test_editing_a_missing_record_is_404(api, path, body):
    assert api.put(f"/api/v1/{path}/999", json=body).status_code == 404


def test_departments_without_a_description_are_listed(api):
    [department] = api.get("/api/v1/departments/").json()
    assert department["description"] is None
