import pytest

from backend.app.database.session import SessionLocal
from backend.app.etl.orchestrator import (
    ETL_STEPS,
    EtlStepError,
    run_etl_pipeline,
)
from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project


def test_etl_steps_are_in_dependency_order():
    order = [name for name, *_ in ETL_STEPS]

    assert order == [
        "companies",
        "departments",
        "employees",
        "clients",
        "projects",
        "campaigns",
        "business_kpis",
    ]


def _write_happy_path_csvs(tmp_path, company_name, department_name):
    companies_csv = tmp_path / "companies.csv"
    companies_csv.write_text(
        "name,industry,headquarters,ceo\n"
        f"{company_name},Test Industry,Test City,Test CEO\n"
    )

    departments_csv = tmp_path / "departments.csv"
    departments_csv.write_text(
        "name,description,company_name\n"
        f"__OrchE2EDept__,Test department,{company_name}\n"
    )

    employees_csv = tmp_path / "employees.csv"
    employees_csv.write_text(
        "employee_id,full_name,email,department,job_title,location,"
        "employment_type,hire_date,annual_salary\n"
        "ORCH_E2E_EMP,Test Employee,orch.e2e.emp@example.com,"
        f"{department_name},Analyst,Test City,Full-Time,2024-01-01,50000\n"
    )

    clients_csv = tmp_path / "clients.csv"
    clients_csv.write_text(
        "client_id,company_name,client_name,industry,contact_person,"
        "email,location,contract_start_date,contract_end_date,"
        "annual_contract_value,status\n"
        f"ORCH_E2E_CLI,{company_name},Test Client,Test,Test Contact,"
        "orch.e2e@example.com,Test City,2024-01-01,,100000,active\n"
    )

    projects_csv = tmp_path / "projects.csv"
    projects_csv.write_text(
        "project_id,company_name,client_id,project_name,description,"
        "project_type,status,start_date,end_date,budget\n"
        f"ORCH_E2E_PRJ,{company_name},ORCH_E2E_CLI,Test Project,"
        "Test description,Test,active,2024-01-01,,100000\n"
    )

    campaigns_csv = tmp_path / "campaigns.csv"
    campaigns_csv.write_text(
        "campaign_id,project_id,campaign_name,campaign_type,status,"
        "start_date,end_date,budget,revenue_generated\n"
        "ORCH_E2E_CMP,ORCH_E2E_PRJ,Test Campaign,Test,planned,"
        "2024-01-01,,50000,0\n"
    )

    business_kpis_csv = tmp_path / "business_kpis.csv"
    business_kpis_csv.write_text(
        "metric_name,metric_value,unit,year,department_name,"
        "company_name\n"
        f"Revenue,100000,USD,2024,{department_name},{company_name}\n"
    )

    return {
        "companies": companies_csv,
        "departments": departments_csv,
        "employees": employees_csv,
        "clients": clients_csv,
        "projects": projects_csv,
        "campaigns": campaigns_csv,
        "business_kpis": business_kpis_csv,
    }


def test_run_etl_pipeline_success_and_idempotency(tmp_path):
    db = SessionLocal()

    company_name = "__OrchE2ECo__"
    department_name = "__OrchE2EDept__"

    raw_files = _write_happy_path_csvs(
        tmp_path, company_name, department_name
    )

    try:
        first_run = run_etl_pipeline(db, raw_files=raw_files)

        assert first_run == {
            "companies": 1,
            "departments": 1,
            "employees": 1,
            "clients": 1,
            "projects": 1,
            "campaigns": 1,
            "business_kpis": 1,
        }

        company = (
            db.query(Company)
            .filter(Company.name == company_name)
            .first()
        )
        department = (
            db.query(Department)
            .filter(Department.name == department_name)
            .first()
        )
        client = (
            db.query(Client)
            .filter(Client.client_id == "ORCH_E2E_CLI")
            .first()
        )
        project = (
            db.query(Project)
            .filter(Project.project_id == "ORCH_E2E_PRJ")
            .first()
        )
        campaign = (
            db.query(Campaign)
            .filter(Campaign.campaign_id == "ORCH_E2E_CMP")
            .first()
        )
        kpi = (
            db.query(BusinessKPI)
            .filter(
                BusinessKPI.department_id == department.id,
                BusinessKPI.metric_name == "Revenue",
                BusinessKPI.year == 2024,
            )
            .first()
        )

        assert department.company_id == company.id
        assert client.company_id == company.id
        assert project.company_id == company.id
        assert project.client_id == client.id
        assert campaign.project_id == project.id
        assert kpi is not None

        employee = (
            db.query(Employee)
            .filter(Employee.employee_id == "ORCH_E2E_EMP")
            .first()
        )
        assert employee.department_id == department.id

        second_run = run_etl_pipeline(db, raw_files=raw_files)

        assert second_run == {
            "companies": 0,
            "departments": 0,
            "employees": 0,
            "clients": 0,
            "projects": 0,
            "campaigns": 0,
            "business_kpis": 0,
        }
    finally:
        db.query(Campaign).filter(
            Campaign.campaign_id == "ORCH_E2E_CMP"
        ).delete()
        db.query(Project).filter(
            Project.project_id == "ORCH_E2E_PRJ"
        ).delete()
        db.query(Client).filter(
            Client.client_id == "ORCH_E2E_CLI"
        ).delete()

        department = (
            db.query(Department)
            .filter(Department.name == department_name)
            .first()
        )
        db.query(Employee).filter(
            Employee.employee_id == "ORCH_E2E_EMP"
        ).delete()

        if department:
            db.query(BusinessKPI).filter(
                BusinessKPI.department_id == department.id
            ).delete()
            db.query(Department).filter(
                Department.id == department.id
            ).delete()

        db.query(Company).filter(
            Company.name == company_name
        ).delete()

        db.commit()
        db.close()


def test_run_etl_pipeline_stops_on_missing_reference(tmp_path):
    db = SessionLocal()

    companies_csv = tmp_path / "companies.csv"
    companies_csv.write_text(
        "name,industry,headquarters,ceo\n"
        "__OrchFailCo__,Test,Test City,Test CEO\n"
    )

    departments_csv = tmp_path / "departments.csv"
    departments_csv.write_text(
        "name,description,company_name\n"
        "__OrchFailDept__,Test department,__OrchFailCoWrongName__\n"
    )

    try:
        with pytest.raises(ValueError, match="Company not found") as caught:
            run_etl_pipeline(
                db,
                raw_files={
                    "companies": companies_csv,
                    "departments": departments_csv,
                },
            )

        # The partial run is reported accurately: which step failed,
        # and what earlier steps had already committed.
        assert isinstance(caught.value, EtlStepError)
        assert caught.value.step == "departments"
        assert caught.value.completed == {"companies": 1}

        company = (
            db.query(Company)
            .filter(Company.name == "__OrchFailCo__")
            .first()
        )

        assert company is not None

        assert (
            db.query(Department)
            .filter(Department.name == "__OrchFailDept__")
            .count()
            == 0
        )
    finally:
        db.query(Company).filter(
            Company.name == "__OrchFailCo__"
        ).delete()
        db.commit()
        db.close()


def test_run_etl_pipeline_stops_on_ambiguous_company(tmp_path):
    db = SessionLocal()

    ambiguous_name = "__OrchAmbigCo__"

    company_a = Company(
        name=ambiguous_name,
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    company_b = Company(
        name=ambiguous_name,
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add_all([company_a, company_b])
    db.commit()

    companies_csv = tmp_path / "companies.csv"
    companies_csv.write_text(
        "name,industry,headquarters,ceo\n"
        "__OrchUnrelatedCo__,Test,Test City,Test CEO\n"
    )

    departments_csv = tmp_path / "departments.csv"
    departments_csv.write_text(
        "name,description,company_name\n"
        f"__OrchAmbigDept__,Test department,{ambiguous_name}\n"
    )

    try:
        with pytest.raises(ValueError, match="Ambiguous company name"):
            run_etl_pipeline(
                db,
                raw_files={
                    "companies": companies_csv,
                    "departments": departments_csv,
                },
            )

        unrelated = (
            db.query(Company)
            .filter(Company.name == "__OrchUnrelatedCo__")
            .first()
        )

        assert unrelated is not None

        assert (
            db.query(Department)
            .filter(Department.name == "__OrchAmbigDept__")
            .count()
            == 0
        )
    finally:
        db.query(Company).filter(
            Company.name == "__OrchUnrelatedCo__"
        ).delete()
        db.delete(company_a)
        db.delete(company_b)
        db.commit()
        db.close()


def test_load_companies_dedupes_within_same_batch():
    from backend.app.etl.loaders import load_companies

    db = SessionLocal()

    duplicate_name = "__OrchBatchDupCo__"

    try:
        records = [
            {
                "name": duplicate_name,
                "industry": "Test",
                "headquarters": "Test City",
                "ceo": "Test CEO",
            },
            {
                "name": duplicate_name,
                "industry": "Different",
                "headquarters": "Different City",
                "ceo": "Different CEO",
            },
        ]

        loaded = load_companies(db, records)

        assert loaded == 1

        rows = (
            db.query(Company)
            .filter(Company.name == duplicate_name)
            .all()
        )

        assert len(rows) == 1
    finally:
        db.query(Company).filter(
            Company.name == duplicate_name
        ).delete()
        db.commit()
        db.close()
