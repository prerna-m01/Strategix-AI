from datetime import date

from backend.app.database.session import SessionLocal
from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project
from backend.app.services.analytics_service import AnalyticsService


def _create_company(db, suffix, name=None):
    company = Company(
        name=name or f"__AnalyticsCo{suffix}__",
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


def _create_department(db, company, suffix):
    department = Department(
        name=f"__AnalyticsDept{suffix}__",
        description="Test department",
        company_id=company.id,
    )
    db.add(department)
    db.commit()
    db.refresh(department)
    return department


def _create_employee(db, department, suffix, salary):
    employee = Employee(
        employee_id=f"ANALYTICS_EMP_{suffix}",
        full_name=f"Test Employee {suffix}",
        email=f"analytics.emp.{suffix.lower()}@example.com",
        department_id=department.id,
        job_title="Test Role",
        location="Test City",
        employment_type="Full-Time",
        hire_date=date(2024, 1, 1),
        annual_salary=salary,
    )
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


def _create_client(db, company, suffix):
    client = Client(
        client_id=f"ANALYTICS_CLI_{suffix}",
        company_id=company.id,
        client_name=f"Test Client {suffix}",
        industry="Test",
        contact_person="Test Contact",
        email=f"analytics.cli.{suffix.lower()}@example.com",
        location="Test City",
        contract_start_date=date(2024, 1, 1),
        contract_end_date=None,
        annual_contract_value=100000,
        status="active",
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


def _create_project(db, company, client, suffix, status="active", budget=100000):
    project = Project(
        project_id=f"ANALYTICS_PRJ_{suffix}",
        company_id=company.id,
        client_id=client.id,
        project_name=f"Test Project {suffix}",
        description="Test description",
        project_type="Test",
        status=status,
        start_date=date(2024, 1, 1),
        end_date=None,
        budget=budget,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def _create_campaign(db, project, suffix, budget, revenue_generated):
    campaign = Campaign(
        campaign_id=f"ANALYTICS_CMP_{suffix}",
        project_id=project.id,
        campaign_name=f"Test Campaign {suffix}",
        campaign_type="Test",
        status="active",
        start_date=date(2024, 1, 1),
        end_date=None,
        budget=budget,
        revenue_generated=revenue_generated,
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


def _create_kpi(db, department, metric_name, year, value, unit="USD"):
    kpi = BusinessKPI(
        metric_name=metric_name,
        metric_value=value,
        unit=unit,
        year=year,
        department_id=department.id,
    )
    db.add(kpi)
    db.commit()
    db.refresh(kpi)
    return kpi


def _cleanup(
    db,
    companies=(),
    departments=(),
    employees=(),
    clients=(),
    projects=(),
    campaigns=(),
    kpis=(),
):
    for campaign in campaigns:
        db.query(Campaign).filter(Campaign.id == campaign.id).delete()
    for project in projects:
        db.query(Project).filter(Project.id == project.id).delete()
    for kpi in kpis:
        db.query(BusinessKPI).filter(BusinessKPI.id == kpi.id).delete()
    for employee in employees:
        db.query(Employee).filter(Employee.id == employee.id).delete()
    for client in clients:
        db.query(Client).filter(Client.id == client.id).delete()
    for department in departments:
        db.query(Department).filter(
            Department.id == department.id
        ).delete()
    for company in companies:
        db.query(Company).filter(Company.id == company.id).delete()
    db.commit()


def test_headcount_by_department_counts_employees_correctly():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "Headcount")
    department = _create_department(db, company, "Headcount")
    employee_a = _create_employee(db, department, "HC_A", 50000)
    employee_b = _create_employee(db, department, "HC_B", 60000)

    try:
        results = {
            row["department_id"]: row
            for row in service.headcount_by_department()
        }

        assert results[department.id]["employee_count"] == 2
        assert results[department.id]["company_id"] == company.id
    finally:
        _cleanup(
            db,
            companies=[company],
            departments=[department],
            employees=[employee_a, employee_b],
        )
        db.close()


def test_headcount_by_department_includes_empty_department():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "EmptyDept")
    department = _create_department(db, company, "EmptyDept")

    try:
        results = {
            row["department_id"]: row
            for row in service.headcount_by_department()
        }

        assert results[department.id]["employee_count"] == 0
    finally:
        _cleanup(db, companies=[company], departments=[department])
        db.close()


def test_average_salary_by_department_computes_correct_average():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "AvgSalary")
    department = _create_department(db, company, "AvgSalary")
    employee_a = _create_employee(db, department, "SAL_A", 50000)
    employee_b = _create_employee(db, department, "SAL_B", 70000)

    try:
        results = {
            row["department_id"]: row
            for row in service.average_salary_by_department()
        }

        assert results[department.id]["average_salary"] == 60000.0
        assert results[department.id]["employee_count"] == 2
    finally:
        _cleanup(
            db,
            companies=[company],
            departments=[department],
            employees=[employee_a, employee_b],
        )
        db.close()


def test_project_counts_by_status():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "ProjStatus")
    client = _create_client(db, company, "ProjStatus")
    project_active = _create_project(
        db, company, client, "PS_ACTIVE", status="__analytics_active__"
    )
    project_planned = _create_project(
        db, company, client, "PS_PLANNED", status="__analytics_planned__"
    )

    try:
        results = {
            row["status"]: row["project_count"]
            for row in service.project_counts_by_status()
        }

        assert results["__analytics_active__"] == 1
        assert results["__analytics_planned__"] == 1
    finally:
        _cleanup(
            db,
            companies=[company],
            clients=[client],
            projects=[project_active, project_planned],
        )
        db.close()


def test_project_counts_by_company():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "ProjByCo")
    client = _create_client(db, company, "ProjByCo")
    project_a = _create_project(db, company, client, "PBC_A")
    project_b = _create_project(db, company, client, "PBC_B")

    try:
        results = {
            row["company_id"]: row["project_count"]
            for row in service.project_counts_by_company()
        }

        assert results[company.id] == 2
    finally:
        _cleanup(
            db,
            companies=[company],
            clients=[client],
            projects=[project_a, project_b],
        )
        db.close()


def test_campaign_budget_vs_revenue_computes_net_return_and_roi():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "CampaignROI")
    client = _create_client(db, company, "CampaignROI")
    project = _create_project(db, company, client, "CampaignROI")
    campaign = _create_campaign(
        db, project, "ROI", budget=100000, revenue_generated=150000
    )

    try:
        results = {
            row["campaign_id"]: row
            for row in service.campaign_budget_vs_revenue()
        }

        row = results[campaign.id]
        assert row["budget"] == 100000.0
        assert row["revenue_generated"] == 150000.0
        assert row["net_return"] == 50000.0
        assert row["roi_percent"] == 50.0
        assert row["project_id"] == project.id
    finally:
        _cleanup(
            db,
            companies=[company],
            clients=[client],
            projects=[project],
            campaigns=[campaign],
        )
        db.close()


def test_campaign_budget_vs_revenue_handles_zero_budget():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "CampaignZero")
    client = _create_client(db, company, "CampaignZero")
    project = _create_project(db, company, client, "CampaignZero")
    campaign = _create_campaign(
        db, project, "ZERO", budget=0, revenue_generated=0
    )

    try:
        results = {
            row["campaign_id"]: row
            for row in service.campaign_budget_vs_revenue()
        }

        row = results[campaign.id]
        assert row["roi_percent"] is None
        assert row["net_return"] == 0.0
    finally:
        _cleanup(
            db,
            companies=[company],
            clients=[client],
            projects=[project],
            campaigns=[campaign],
        )
        db.close()


def test_client_project_summary_counts_and_sums_budget():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "ClientSummary")
    client = _create_client(db, company, "ClientSummary")
    project_a = _create_project(
        db, company, client, "CS_A", budget=100000
    )
    project_b = _create_project(
        db, company, client, "CS_B", budget=50000
    )

    try:
        results = {
            row["client_id"]: row
            for row in service.client_project_summary()
        }

        row = results[client.id]
        assert row["project_count"] == 2
        assert row["total_project_budget"] == 150000.0
    finally:
        _cleanup(
            db,
            companies=[company],
            clients=[client],
            projects=[project_a, project_b],
        )
        db.close()


def test_client_project_summary_includes_client_with_no_projects():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "ClientNoProj")
    client = _create_client(db, company, "ClientNoProj")

    try:
        results = {
            row["client_id"]: row
            for row in service.client_project_summary()
        }

        row = results[client.id]
        assert row["project_count"] == 0
        assert row["total_project_budget"] == 0.0
    finally:
        _cleanup(db, companies=[company], clients=[client])
        db.close()


def test_department_kpi_latest_picks_max_year():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "KPILatest")
    department = _create_department(db, company, "KPILatest")
    kpi_2022 = _create_kpi(
        db, department, "__AnalyticsRevenue__", 2022, 100.0
    )
    kpi_2024 = _create_kpi(
        db, department, "__AnalyticsRevenue__", 2024, 300.0
    )
    kpi_2023 = _create_kpi(
        db, department, "__AnalyticsRevenue__", 2023, 200.0
    )

    try:
        latest = {
            (row["department_id"], row["metric_name"]): row
            for row in service.department_kpi_latest()
        }

        row = latest[(department.id, "__AnalyticsRevenue__")]
        assert row["year"] == 2024
        assert row["metric_value"] == 300.0
    finally:
        _cleanup(
            db,
            companies=[company],
            departments=[department],
            kpis=[kpi_2022, kpi_2024, kpi_2023],
        )
        db.close()


def test_department_kpi_by_year_returns_full_trend():
    db = SessionLocal()
    service = AnalyticsService(db)

    company = _create_company(db, "KPITrend")
    department = _create_department(db, company, "KPITrend")
    kpi_2023 = _create_kpi(
        db, department, "__AnalyticsHeadcount__", 2023, 10.0, unit="count"
    )
    kpi_2024 = _create_kpi(
        db, department, "__AnalyticsHeadcount__", 2024, 15.0, unit="count"
    )

    try:
        trend = [
            row
            for row in service.department_kpi_by_year()
            if row["department_id"] == department.id
        ]

        assert [row["year"] for row in trend] == [2023, 2024]
        assert [row["metric_value"] for row in trend] == [10.0, 15.0]
    finally:
        _cleanup(
            db,
            companies=[company],
            departments=[department],
            kpis=[kpi_2023, kpi_2024],
        )
        db.close()


def test_kpi_yearly_aggregates_computes_avg_min_max():
    db = SessionLocal()
    service = AnalyticsService(db)

    company_a = _create_company(db, "KPIAggA")
    department_a = _create_department(db, company_a, "KPIAggA")
    company_b = _create_company(db, "KPIAggB")
    department_b = _create_department(db, company_b, "KPIAggB")

    kpi_a = _create_kpi(
        db, department_a, "__AnalyticsAggMetric__", 2024, 100.0
    )
    kpi_b = _create_kpi(
        db, department_b, "__AnalyticsAggMetric__", 2024, 200.0
    )

    try:
        aggregates = {
            (row["year"], row["metric_name"]): row
            for row in service.kpi_yearly_aggregates()
        }

        row = aggregates[(2024, "__AnalyticsAggMetric__")]
        assert row["data_points"] == 2
        assert row["average_value"] == 150.0
        assert row["min_value"] == 100.0
        assert row["max_value"] == 200.0
    finally:
        _cleanup(
            db,
            companies=[company_a, company_b],
            departments=[department_a, department_b],
            kpis=[kpi_a, kpi_b],
        )
        db.close()


def test_duplicate_company_names_are_not_merged_in_headcount():
    """Two distinct companies that happen to share the same name (the
    real-world condition already present in this database) must remain
    two separate rows, each with its own correct headcount, because
    grouping is by Company.id, not Company.name."""
    db = SessionLocal()
    service = AnalyticsService(db)

    shared_name = "__AnalyticsDuplicateCo__"
    company_a = _create_company(db, "DupA", name=shared_name)
    company_b = _create_company(db, "DupB", name=shared_name)

    department_a = _create_department(db, company_a, "DupA")
    department_b = _create_department(db, company_b, "DupB")

    employee_a = _create_employee(db, department_a, "DUP_A", 50000)
    employee_b1 = _create_employee(db, department_b, "DUP_B1", 50000)
    employee_b2 = _create_employee(db, department_b, "DUP_B2", 50000)

    try:
        results = {
            row["department_id"]: row
            for row in service.headcount_by_department()
        }

        row_a = results[department_a.id]
        row_b = results[department_b.id]

        assert row_a["company_id"] == company_a.id
        assert row_a["employee_count"] == 1

        assert row_b["company_id"] == company_b.id
        assert row_b["employee_count"] == 2

        assert row_a["company_name"] == shared_name
        assert row_b["company_name"] == shared_name
        assert row_a["company_id"] != row_b["company_id"]
    finally:
        _cleanup(
            db,
            companies=[company_a, company_b],
            departments=[department_a, department_b],
            employees=[employee_a, employee_b1, employee_b2],
        )
        db.close()


def test_duplicate_company_names_are_not_merged_in_project_counts():
    db = SessionLocal()
    service = AnalyticsService(db)

    shared_name = "__AnalyticsDuplicateProjCo__"
    company_a = _create_company(db, "DupProjA", name=shared_name)
    company_b = _create_company(db, "DupProjB", name=shared_name)

    client_a = _create_client(db, company_a, "DupProjA")
    client_b = _create_client(db, company_b, "DupProjB")

    project_a = _create_project(db, company_a, client_a, "DupProjA")
    project_b1 = _create_project(db, company_b, client_b, "DupProjB1")
    project_b2 = _create_project(db, company_b, client_b, "DupProjB2")

    try:
        results = {
            row["company_id"]: row["project_count"]
            for row in service.project_counts_by_company()
        }

        assert results[company_a.id] == 1
        assert results[company_b.id] == 2
    finally:
        _cleanup(
            db,
            companies=[company_a, company_b],
            clients=[client_a, client_b],
            projects=[project_a, project_b1, project_b2],
        )
        db.close()
