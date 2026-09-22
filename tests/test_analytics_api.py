from datetime import date

from fastapi.testclient import TestClient

from backend.app.auth.jwt import create_access_token
from backend.app.database.session import SessionLocal
from backend.app.main import app
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.project import Project


client = TestClient(app)


ANALYTICS_ENDPOINTS = [
    "/api/v1/analytics/headcount-by-department",
    "/api/v1/analytics/average-salary-by-department",
    "/api/v1/analytics/project-counts-by-status",
    "/api/v1/analytics/project-counts-by-company",
    "/api/v1/analytics/campaign-budget-vs-revenue",
    "/api/v1/analytics/client-project-summary",
    "/api/v1/analytics/department-kpi-latest",
    "/api/v1/analytics/department-kpi-by-year",
    "/api/v1/analytics/kpi-yearly-aggregates",
]


def _auth_headers():
    token = create_access_token({"sub": "admin@strategix.ai"})
    return {"Authorization": f"Bearer {token}"}


def test_analytics_routes_registered_in_openapi_schema():
    schema = app.openapi()
    paths = schema["paths"]

    for endpoint in ANALYTICS_ENDPOINTS:
        assert endpoint in paths, f"Missing route: {endpoint}"


def test_analytics_endpoints_require_authentication():
    for endpoint in ANALYTICS_ENDPOINTS:
        response = client.get(endpoint)

        assert response.status_code in (
            401,
            403,
        ), f"Unexpected status for {endpoint}: {response.status_code}"


def test_analytics_endpoints_return_200_with_list_for_authenticated_user():
    headers = _auth_headers()

    for endpoint in ANALYTICS_ENDPOINTS:
        response = client.get(endpoint, headers=headers)

        assert response.status_code == 200, endpoint
        assert isinstance(response.json(), list), endpoint


def test_headcount_by_department_endpoint_shape():
    response = client.get(
        "/api/v1/analytics/headcount-by-department",
        headers=_auth_headers(),
    )

    assert response.status_code == 200

    body = response.json()
    assert len(body) > 0

    row = body[0]
    assert set(row.keys()) == {
        "department_id",
        "department_name",
        "company_id",
        "company_name",
        "employee_count",
    }


def test_average_salary_by_department_endpoint_shape():
    response = client.get(
        "/api/v1/analytics/average-salary-by-department",
        headers=_auth_headers(),
    )

    assert response.status_code == 200

    for row in response.json():
        assert set(row.keys()) == {
            "department_id",
            "department_name",
            "employee_count",
            "average_salary",
        }


def test_project_counts_by_status_endpoint_shape():
    response = client.get(
        "/api/v1/analytics/project-counts-by-status",
        headers=_auth_headers(),
    )

    assert response.status_code == 200

    for row in response.json():
        assert set(row.keys()) == {"status", "project_count"}


def test_project_counts_by_company_reflects_duplicate_names_as_distinct_ids():
    """The real database already contains 4 companies literally named
    'Publicis Groupe'. The endpoint must expose them as separate rows
    with distinct company_id values, never merge them by name."""
    response = client.get(
        "/api/v1/analytics/project-counts-by-company",
        headers=_auth_headers(),
    )

    assert response.status_code == 200

    body = response.json()

    publicis_rows = [
        row for row in body if row["company_name"] == "Publicis Groupe"
    ]

    assert len(publicis_rows) >= 4

    company_ids = {row["company_id"] for row in publicis_rows}
    assert len(company_ids) == len(publicis_rows)


def test_department_kpi_latest_reflects_preexisting_stray_row():
    """Read-only check that the known pre-existing Business KPI row
    (department id 2, metric 'Revenue', year 2025) is correctly
    surfaced through the API without being modified."""
    response = client.get(
        "/api/v1/analytics/department-kpi-latest",
        headers=_auth_headers(),
    )

    assert response.status_code == 200

    matches = [
        row
        for row in response.json()
        if row["department_id"] == 2 and row["metric_name"] == "Revenue"
    ]

    assert len(matches) == 1
    assert matches[0]["year"] == 2025
    assert matches[0]["metric_value"] == 120.5
    assert matches[0]["unit"] == "Million USD"


def test_department_kpi_by_year_endpoint_shape():
    response = client.get(
        "/api/v1/analytics/department-kpi-by-year",
        headers=_auth_headers(),
    )

    assert response.status_code == 200

    for row in response.json():
        assert set(row.keys()) == {
            "department_id",
            "department_name",
            "company_id",
            "company_name",
            "metric_name",
            "year",
            "metric_value",
            "unit",
        }


def test_kpi_yearly_aggregates_endpoint_shape():
    response = client.get(
        "/api/v1/analytics/kpi-yearly-aggregates",
        headers=_auth_headers(),
    )

    assert response.status_code == 200

    for row in response.json():
        assert set(row.keys()) == {
            "year",
            "metric_name",
            "unit",
            "data_points",
            "average_value",
            "min_value",
            "max_value",
        }


def test_client_project_summary_endpoint_empty_result_for_new_client():
    db = SessionLocal()

    company = Company(
        name="__AnalyticsAPICo__",
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add(company)
    db.commit()
    db.refresh(company)

    isolated_client = Client(
        client_id="ANALYTICS_API_CLI",
        company_id=company.id,
        client_name="Analytics API Test Client",
        industry="Test",
        contact_person="Test Contact",
        email="analytics.api.client@example.com",
        location="Test City",
        contract_start_date=date(2024, 1, 1),
        contract_end_date=None,
        annual_contract_value=100000,
        status="active",
    )
    db.add(isolated_client)
    db.commit()
    db.refresh(isolated_client)

    try:
        response = client.get(
            "/api/v1/analytics/client-project-summary",
            headers=_auth_headers(),
        )

        assert response.status_code == 200

        matches = [
            row
            for row in response.json()
            if row["client_id"] == isolated_client.id
        ]

        assert len(matches) == 1
        assert matches[0]["project_count"] == 0
        assert matches[0]["total_project_budget"] == 0.0
    finally:
        db.query(Client).filter(
            Client.id == isolated_client.id
        ).delete()
        db.query(Company).filter(Company.id == company.id).delete()
        db.commit()
        db.close()


def test_campaign_budget_vs_revenue_endpoint_integration():
    """End-to-end check that the endpoint correctly wires through
    AnalyticsService -> AnalyticsRepository for a freshly-created
    campaign, including the computed ROI arithmetic."""
    from backend.app.models.campaign import Campaign

    db = SessionLocal()

    company = Company(
        name="__AnalyticsAPICampaignCo__",
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add(company)
    db.commit()
    db.refresh(company)

    isolated_client = Client(
        client_id="ANALYTICS_API_CMP_CLI",
        company_id=company.id,
        client_name="Analytics API Campaign Client",
        industry="Test",
        contact_person="Test Contact",
        email="analytics.api.campaign.client@example.com",
        location="Test City",
        contract_start_date=date(2024, 1, 1),
        contract_end_date=None,
        annual_contract_value=100000,
        status="active",
    )
    db.add(isolated_client)
    db.commit()
    db.refresh(isolated_client)

    project = Project(
        project_id="ANALYTICS_API_CMP_PRJ",
        company_id=company.id,
        client_id=isolated_client.id,
        project_name="Analytics API Campaign Project",
        description="Test description",
        project_type="Test",
        status="active",
        start_date=date(2024, 1, 1),
        end_date=None,
        budget=100000,
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    campaign = Campaign(
        campaign_id="ANALYTICS_API_CMP",
        project_id=project.id,
        campaign_name="Analytics API Campaign",
        campaign_type="Test",
        status="active",
        start_date=date(2024, 1, 1),
        end_date=None,
        budget=100000,
        revenue_generated=125000,
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)

    try:
        response = client.get(
            "/api/v1/analytics/campaign-budget-vs-revenue",
            headers=_auth_headers(),
        )

        assert response.status_code == 200

        matches = [
            row
            for row in response.json()
            if row["campaign_id"] == campaign.id
        ]

        assert len(matches) == 1
        row = matches[0]
        assert row["budget"] == 100000.0
        assert row["revenue_generated"] == 125000.0
        assert row["net_return"] == 25000.0
        assert row["roi_percent"] == 25.0
    finally:
        db.query(Campaign).filter(
            Campaign.id == campaign.id
        ).delete()
        db.query(Project).filter(Project.id == project.id).delete()
        db.query(Client).filter(
            Client.id == isolated_client.id
        ).delete()
        db.query(Company).filter(Company.id == company.id).delete()
        db.commit()
        db.close()
