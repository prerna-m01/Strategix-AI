"""Exact-value analytics checks against known fixture data in an
isolated SQLite database (see conftest.sqlite_db), including the
empty-dataset case and join fan-out that could double count."""

from datetime import date

from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project
from backend.app.services.analytics_service import AnalyticsService


def _employee(code, department_id, salary):
    return Employee(
        employee_id=code,
        full_name=code,
        email=f"{code}@example.com",
        department_id=department_id,
        job_title="t",
        location="l",
        employment_type="Full-Time",
        hire_date=date(2020, 1, 1),
        annual_salary=salary,
    )


def _seed(db):
    company = Company(name="Co", industry="i", headquarters="h", ceo="c")
    empty_company = Company(name="Empty Co", industry="i", headquarters="h", ceo="c")
    db.add_all([company, empty_company])
    db.flush()

    sales = Department(name="Sales", company_id=company.id)
    empty_department = Department(name="Empty", company_id=company.id)
    db.add_all([sales, empty_department])
    db.flush()

    db.add_all(
        [
            _employee("E1", sales.id, 100_000),
            _employee("E2", sales.id, 50_000),
        ]
    )

    client = Client(
        client_id="C1",
        company_id=company.id,
        client_name="Client 1",
        industry="i",
        contact_person="p",
        email="c@example.com",
        location="l",
        contract_start_date=date(2024, 1, 1),
        annual_contract_value=1,
        status="active",
    )
    idle_client = Client(
        client_id="C2",
        company_id=company.id,
        client_name="Client 2",
        industry="i",
        contact_person="p",
        email="c2@example.com",
        location="l",
        contract_start_date=date(2024, 1, 1),
        annual_contract_value=1,
        status="active",
    )
    db.add_all([client, idle_client])
    db.flush()

    project_a = Project(
        project_id="P1", company_id=company.id, client_id=client.id,
        project_name="A", project_type="t", status="active",
        start_date=date(2024, 1, 1), budget=1000,
    )
    project_b = Project(
        project_id="P2", company_id=company.id, client_id=client.id,
        project_name="B", project_type="t", status="planned",
        start_date=date(2024, 1, 1), budget=500,
    )
    db.add_all([project_a, project_b])
    db.flush()

    # Two campaigns on one project: must not inflate project budgets or
    # counts in the client summary.
    db.add_all(
        [
            Campaign(
                campaign_id="K1", project_id=project_a.id, campaign_name="K1",
                campaign_type="t", status="active", start_date=date(2024, 1, 1),
                budget=200, revenue_generated=300,
            ),
            Campaign(
                campaign_id="K2", project_id=project_a.id, campaign_name="K2",
                campaign_type="t", status="planned", start_date=date(2024, 1, 1),
                budget=0, revenue_generated=0,
            ),
        ]
    )

    db.add_all(
        [
            BusinessKPI(metric_name="Revenue", metric_value=10, unit="USD", year=2023, department_id=sales.id),
            BusinessKPI(metric_name="Revenue", metric_value=30, unit="USD", year=2024, department_id=sales.id),
            BusinessKPI(metric_name="Revenue", metric_value=50, unit="USD", year=2024, department_id=empty_department.id),
        ]
    )
    db.commit()

    return {"company": company, "empty_company": empty_company, "sales": sales,
            "empty_department": empty_department, "client": client, "idle_client": idle_client}


def test_every_analytics_method_returns_empty_list_on_empty_database(sqlite_db):
    service = AnalyticsService(sqlite_db)

    for method in (
        service.headcount_by_department,
        service.average_salary_by_department,
        service.project_counts_by_status,
        service.project_counts_by_company,
        service.campaign_budget_vs_revenue,
        service.client_project_summary,
        service.department_kpi_latest,
        service.department_kpi_by_year,
        service.kpi_yearly_aggregates,
    ):
        assert method() == []


def test_headcount_includes_departments_with_zero_employees(sqlite_db):
    ids = _seed(sqlite_db)

    rows = {row["department_id"]: row["employee_count"]
            for row in AnalyticsService(sqlite_db).headcount_by_department()}

    assert rows == {ids["sales"].id: 2, ids["empty_department"].id: 0}


def test_average_salary_only_covers_departments_with_employees(sqlite_db):
    ids = _seed(sqlite_db)

    rows = AnalyticsService(sqlite_db).average_salary_by_department()

    assert rows == [
        {"department_id": ids["sales"].id, "department_name": "Sales",
         "employee_count": 2, "average_salary": 75_000.0, "currency": "USD"}
    ]


def test_project_counts(sqlite_db):
    ids = _seed(sqlite_db)
    service = AnalyticsService(sqlite_db)

    by_status = {row["status"]: row["project_count"] for row in service.project_counts_by_status()}
    by_company = {row["company_id"]: row["project_count"] for row in service.project_counts_by_company()}

    assert by_status == {"active": 1, "planned": 1}
    assert by_company == {ids["company"].id: 2, ids["empty_company"].id: 0}


def test_campaign_roi_and_zero_budget(sqlite_db):
    _seed(sqlite_db)

    rows = {row["campaign_code"]: row for row in AnalyticsService(sqlite_db).campaign_budget_vs_revenue()}

    assert rows["K1"]["net_return"] == 100.0
    assert rows["K1"]["roi_percent"] == 50.0
    # Zero budget: ROI is undefined, reported as None rather than 0 or inf.
    assert rows["K2"]["roi_percent"] is None


def test_client_summary_is_not_inflated_by_campaign_join(sqlite_db):
    ids = _seed(sqlite_db)

    rows = {row["client_id"]: row for row in AnalyticsService(sqlite_db).client_project_summary()}

    assert rows[ids["client"].id]["project_count"] == 2
    assert rows[ids["client"].id]["total_project_budget"] == 1500.0
    assert rows[ids["idle_client"].id]["project_count"] == 0
    assert rows[ids["idle_client"].id]["total_project_budget"] == 0.0


def test_kpi_latest_by_year_and_aggregates(sqlite_db):
    ids = _seed(sqlite_db)
    service = AnalyticsService(sqlite_db)

    latest = {row["department_id"]: (row["year"], row["metric_value"]) for row in service.department_kpi_latest()}
    assert latest == {ids["sales"].id: (2024, 30.0), ids["empty_department"].id: (2024, 50.0)}

    assert [row["year"] for row in service.department_kpi_by_year()
            if row["department_id"] == ids["sales"].id] == [2023, 2024]

    aggregates = {row["year"]: row for row in service.kpi_yearly_aggregates()}
    assert aggregates[2024]["data_points"] == 2
    assert aggregates[2024]["average_value"] == 40.0
    assert aggregates[2024]["min_value"] == 30.0
    assert aggregates[2024]["max_value"] == 50.0
    assert aggregates[2023]["data_points"] == 1


def test_companies_sharing_a_name_stay_separate_rows(sqlite_db):
    """Replaces a check that relied on duplicate "Publicis Groupe" rows
    happening to exist in the shared development database: same-named
    companies must come back as separate rows keyed by company_id,
    never merged by name."""
    first = Company(name="Twin Co", industry="i", headquarters="h", ceo="c")
    second = Company(name="Twin Co", industry="i", headquarters="h", ceo="c")
    sqlite_db.add_all([first, second])
    sqlite_db.flush()

    rows = [
        row
        for row in AnalyticsService(sqlite_db).project_counts_by_company()
        if row["company_name"] == "Twin Co"
    ]

    assert sorted(row["company_id"] for row in rows) == sorted([first.id, second.id])
