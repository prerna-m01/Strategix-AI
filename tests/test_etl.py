from datetime import date

import pandas as pd
import pytest

from backend.app.database.session import SessionLocal
from backend.app.etl.loaders import (
    load_business_kpis,
    load_campaigns,
    load_clients,
    load_companies,
    load_departments,
    load_employees,
    load_projects,
    resolve_client_id,
    resolve_company_id,
    resolve_department_id,
    resolve_project_id,
)
from backend.app.etl.transformers import (
    clean_column_names,
    remove_empty_rows,
)
from backend.app.etl.validators import (
    validate_not_empty,
    validate_required_columns,
)
from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project


def test_clean_column_names():

    df = pd.DataFrame(
        columns=[
            "Employee ID",
            "Full Name",
            "Annual Salary",
        ]
    )

    result = clean_column_names(df)

    assert list(result.columns) == [
        "employee_id",
        "full_name",
        "annual_salary",
    ]


def test_remove_empty_rows():

    df = pd.DataFrame(
        [
            {"name": "Alice", "salary": 50000},
            {"name": None, "salary": None},
        ]
    )

    result = remove_empty_rows(df)

    assert len(result) == 1


def test_validate_required_columns():

    df = pd.DataFrame(
        columns=[
            "employee_id",
            "full_name",
        ]
    )

    validate_required_columns(
        df,
        ["employee_id", "full_name"],
    )


def test_validate_missing_columns():

    df = pd.DataFrame(
        columns=["employee_id"]
    )

    with pytest.raises(ValueError):

        validate_required_columns(
            df,
            [
                "employee_id",
                "full_name",
            ],
        )


def test_validate_not_empty():

    df = pd.DataFrame(
        [{"employee_id": "EMP001"}]
    )

    validate_not_empty(df)


def test_validate_empty_dataset():

    df = pd.DataFrame()

    with pytest.raises(ValueError):

        validate_not_empty(df)

def test_process_employee_records(tmp_path):

    csv_file = tmp_path / "employees.csv"

    csv_file.write_text(
        "employee_id,full_name,email,department,"
        "job_title,location,employment_type,hire_date,"
        "annual_salary\n"
        "EMP001,Alice Smith,alice@example.com,Engineering,"
        "Engineer,Delhi,Full-Time,2026-01-15,750000\n"
    )

    from backend.app.etl.pipeline import process_employee_csv

    records = process_employee_csv(csv_file)

    assert len(records) == 1
    assert records[0]["employee_id"] == "EMP001"
    assert records[0]["full_name"] == "Alice Smith"
    assert records[0]["department"] == "Engineering"
    assert records[0]["annual_salary"] == 750000


def _create_test_company_and_department(db, suffix):
    company = Company(
        name=f"__ETLTestCo{suffix}__",
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add(company)
    db.commit()
    db.refresh(company)

    department = Department(
        name=f"__ETLTestDept{suffix}__",
        description="Test department",
        company_id=company.id,
    )
    db.add(department)
    db.commit()
    db.refresh(department)

    return company, department


def test_resolve_department_id_success():
    db = SessionLocal()

    company, department = _create_test_company_and_department(
        db, "Resolve"
    )

    try:
        resolved_id = resolve_department_id(
            db, department.name, company.name
        )

        assert resolved_id == department.id
    finally:
        db.delete(department)
        db.delete(company)
        db.commit()
        db.close()


def test_resolve_department_id_missing():
    db = SessionLocal()

    company, department = _create_test_company_and_department(
        db, "ResolveMissing"
    )

    try:
        with pytest.raises(ValueError):
            resolve_department_id(
                db, "__NoSuchDepartment__", company.name
            )
    finally:
        db.delete(department)
        db.delete(company)
        db.commit()
        db.close()


def test_resolve_department_id_scoped_to_company():
    """Same department name under two different companies must resolve
    to the correct company-specific department, not raise ambiguous."""
    db = SessionLocal()

    company_a, department_a = _create_test_company_and_department(
        db, "ScopeA"
    )

    company_b = Company(
        name="__ETLTestCoScopeB__",
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add(company_b)
    db.commit()
    db.refresh(company_b)

    department_b = Department(
        name=department_a.name,
        description="Test department",
        company_id=company_b.id,
    )
    db.add(department_b)
    db.commit()
    db.refresh(department_b)

    try:
        resolved_a = resolve_department_id(
            db, department_a.name, company_a.name
        )
        resolved_b = resolve_department_id(
            db, department_a.name, company_b.name
        )

        assert resolved_a == department_a.id
        assert resolved_b == department_b.id
        assert resolved_a != resolved_b
    finally:
        db.delete(department_a)
        db.delete(department_b)
        db.delete(company_a)
        db.delete(company_b)
        db.commit()
        db.close()


def test_load_employees_resolves_department_by_name():
    db = SessionLocal()

    company, department = _create_test_company_and_department(
        db, "Loader"
    )

    employee_id = "EMP_ETL_TEST_LOADER"

    try:
        records = [
            {
                "employee_id": employee_id,
                "full_name": "ETL Test Employee",
                "email": "etl.test.loader@example.com",
                "department": department.name,
                "job_title": "Tester",
                "location": "Test City",
                "employment_type": "Full-Time",
                "hire_date": date(2026, 1, 1),
                "annual_salary": 500000,
            }
        ]

        loaded = load_employees(db, records, company.name)

        assert loaded == 1

        employee = (
            db.query(Employee)
            .filter(Employee.employee_id == employee_id)
            .first()
        )

        assert employee is not None
        assert employee.department_id == department.id
    finally:
        db.query(Employee).filter(
            Employee.employee_id == employee_id
        ).delete()
        db.delete(department)
        db.delete(company)
        db.commit()
        db.close()


def test_load_employees_missing_department_raises():
    db = SessionLocal()

    company, department = _create_test_company_and_department(
        db, "LoaderMissingDept"
    )

    try:
        records = [
            {
                "employee_id": "EMP_ETL_TEST_MISSING_DEPT",
                "full_name": "ETL Test Employee",
                "email": "etl.test.missingdept@example.com",
                "department": "__NoSuchDepartment__",
                "job_title": "Tester",
                "location": "Test City",
                "employment_type": "Full-Time",
                "hire_date": date(2026, 1, 1),
                "annual_salary": 500000,
            }
        ]

        with pytest.raises(ValueError):
            load_employees(db, records, company.name)
    finally:
        db.rollback()
        db.delete(department)
        db.delete(company)
        db.commit()
        db.close()


def test_load_employees_is_idempotent():
    db = SessionLocal()

    company, department = _create_test_company_and_department(
        db, "LoaderIdempotent"
    )

    employee_id = "EMP_ETL_TEST_IDEMPOTENT"

    try:
        records = [
            {
                "employee_id": employee_id,
                "full_name": "ETL Test Employee",
                "email": "etl.test.idempotent@example.com",
                "department": department.name,
                "job_title": "Tester",
                "location": "Test City",
                "employment_type": "Full-Time",
                "hire_date": date(2026, 1, 1),
                "annual_salary": 500000,
            }
        ]

        first_load = load_employees(db, records, company.name)
        second_load = load_employees(db, records, company.name)

        assert first_load == 1
        assert second_load == 0

        employees = (
            db.query(Employee)
            .filter(Employee.employee_id == employee_id)
            .all()
        )

        assert len(employees) == 1
    finally:
        db.query(Employee).filter(
            Employee.employee_id == employee_id
        ).delete()
        db.delete(department)
        db.delete(company)
        db.commit()
        db.close()


def test_transform_company_records():

    df = pd.DataFrame(
        [
            {
                "name": "  Acme Corp  ",
                "industry": " Technology ",
                "headquarters": " New York ",
                "ceo": " Jane Doe ",
            }
        ]
    )

    from backend.app.etl.transformers import (
        transform_company_records,
    )

    records = transform_company_records(df)

    assert records[0]["name"] == "Acme Corp"
    assert records[0]["industry"] == "Technology"
    assert records[0]["headquarters"] == "New York"
    assert records[0]["ceo"] == "Jane Doe"


def test_process_company_csv(tmp_path):

    csv_file = tmp_path / "companies.csv"

    csv_file.write_text(
        "name,industry,headquarters,ceo\n"
        "Acme Corp,Technology,New York,Jane Doe\n"
    )

    from backend.app.etl.pipeline import process_company_csv

    records = process_company_csv(csv_file)

    assert len(records) == 1
    assert records[0]["name"] == "Acme Corp"
    assert records[0]["industry"] == "Technology"
    assert records[0]["headquarters"] == "New York"
    assert records[0]["ceo"] == "Jane Doe"


def test_load_companies_creates_new_company():
    db = SessionLocal()

    company_name = "__ETLTestLoaderCompany__"

    try:
        records = [
            {
                "name": company_name,
                "industry": "Test",
                "headquarters": "Test City",
                "ceo": "Test CEO",
            }
        ]

        loaded = load_companies(db, records)

        assert loaded == 1

        company = (
            db.query(Company)
            .filter(Company.name == company_name)
            .first()
        )

        assert company is not None
        assert company.industry == "Test"
    finally:
        db.query(Company).filter(
            Company.name == company_name
        ).delete()
        db.commit()
        db.close()


def test_load_companies_skips_existing_company():
    db = SessionLocal()

    company_name = "__ETLTestLoaderDuplicateCompany__"

    existing = Company(
        name=company_name,
        industry="Original",
        headquarters="Original City",
        ceo="Original CEO",
    )
    db.add(existing)
    db.commit()
    db.refresh(existing)

    try:
        records = [
            {
                "name": company_name,
                "industry": "Different",
                "headquarters": "Different City",
                "ceo": "Different CEO",
            }
        ]

        loaded = load_companies(db, records)

        assert loaded == 0

        companies = (
            db.query(Company)
            .filter(Company.name == company_name)
            .all()
        )

        assert len(companies) == 1
        assert companies[0].industry == "Original"
    finally:
        db.delete(existing)
        db.commit()
        db.close()


def test_transform_department_records():

    df = pd.DataFrame(
        [
            {
                "name": "  Engineering  ",
                "description": " Product Engineering ",
                "company_name": " Acme Corp ",
            }
        ]
    )

    from backend.app.etl.transformers import (
        transform_department_records,
    )

    records = transform_department_records(df)

    assert records[0]["name"] == "Engineering"
    assert records[0]["description"] == "Product Engineering"
    assert records[0]["company_name"] == "Acme Corp"


def test_process_department_csv(tmp_path):

    csv_file = tmp_path / "departments.csv"

    csv_file.write_text(
        "name,description,company_name\n"
        "Engineering,Product Engineering,Acme Corp\n"
    )

    from backend.app.etl.pipeline import process_department_csv

    records = process_department_csv(csv_file)

    assert len(records) == 1
    assert records[0]["name"] == "Engineering"
    assert records[0]["description"] == "Product Engineering"
    assert records[0]["company_name"] == "Acme Corp"


def _create_test_company(db, suffix):
    company = Company(
        name=f"__ETLDeptTestCo{suffix}__",
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add(company)
    db.commit()
    db.refresh(company)

    return company


def test_resolve_company_id_success():
    db = SessionLocal()

    company = _create_test_company(db, "Resolve")

    try:
        resolved_id = resolve_company_id(db, company.name)

        assert resolved_id == company.id
    finally:
        db.delete(company)
        db.commit()
        db.close()


def test_resolve_company_id_missing():
    db = SessionLocal()

    try:
        with pytest.raises(ValueError):
            resolve_company_id(db, "__NoSuchCompany__")
    finally:
        db.close()


def test_resolve_company_id_ambiguous():
    db = SessionLocal()

    name = "__ETLDeptTestAmbiguousCo__"

    company_a = Company(
        name=name,
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    company_b = Company(
        name=name,
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add_all([company_a, company_b])
    db.commit()

    try:
        with pytest.raises(ValueError):
            resolve_company_id(db, name)
    finally:
        db.delete(company_a)
        db.delete(company_b)
        db.commit()
        db.close()


def test_load_departments_creates_new_department():
    db = SessionLocal()

    company = _create_test_company(db, "Loader")
    department_name = "__ETLDeptTestLoaderDept__"

    try:
        records = [
            {
                "name": department_name,
                "description": "Test department",
                "company_name": company.name,
            }
        ]

        loaded = load_departments(db, records)

        assert loaded == 1

        department = (
            db.query(Department)
            .filter(Department.name == department_name)
            .first()
        )

        assert department is not None
        assert department.company_id == company.id
    finally:
        db.query(Department).filter(
            Department.name == department_name
        ).delete()
        db.delete(company)
        db.commit()
        db.close()


def test_load_departments_skips_existing_department():
    db = SessionLocal()

    company = _create_test_company(db, "LoaderSkip")
    department_name = "__ETLDeptTestSkipDept__"

    existing_department = Department(
        name=department_name,
        description="Original description",
        company_id=company.id,
    )
    db.add(existing_department)
    db.commit()
    db.refresh(existing_department)

    try:
        records = [
            {
                "name": department_name,
                "description": "Different description",
                "company_name": company.name,
            }
        ]

        loaded = load_departments(db, records)

        assert loaded == 0

        departments = (
            db.query(Department)
            .filter(Department.name == department_name)
            .all()
        )

        assert len(departments) == 1
        assert departments[0].description == "Original description"
    finally:
        db.delete(existing_department)
        db.delete(company)
        db.commit()
        db.close()


def test_load_departments_same_name_different_company_not_skipped():
    db = SessionLocal()

    company_a = _create_test_company(db, "MultiA")
    company_b = _create_test_company(db, "MultiB")
    department_name = "__ETLDeptTestMultiCoDept__"

    existing_department = Department(
        name=department_name,
        description="Company A department",
        company_id=company_a.id,
    )
    db.add(existing_department)
    db.commit()
    db.refresh(existing_department)

    try:
        records = [
            {
                "name": department_name,
                "description": "Company B department",
                "company_name": company_b.name,
            }
        ]

        loaded = load_departments(db, records)

        assert loaded == 1

        departments = (
            db.query(Department)
            .filter(Department.name == department_name)
            .all()
        )

        assert len(departments) == 2
    finally:
        db.query(Department).filter(
            Department.name == department_name
        ).delete()
        db.delete(company_a)
        db.delete(company_b)
        db.commit()
        db.close()


def test_transform_client_records():

    df = pd.DataFrame(
        [
            {
                "client_id": " CLI001 ",
                "company_name": " Acme Corp ",
                "client_name": " Widget Inc. ",
                "industry": " Retail ",
                "contact_person": " Jane Doe ",
                "email": " jane.doe@example.com ",
                "location": " New York ",
                "contract_start_date": "2023-03-01",
                "contract_end_date": "2025-03-01",
                "annual_contract_value": "2500000",
                "status": " active ",
            },
            {
                "client_id": " CLI002 ",
                "company_name": " Acme Corp ",
                "client_name": " Gadget LLC ",
                "industry": " Finance ",
                "contact_person": " Sam Patel ",
                "email": " sam.patel@example.com ",
                "location": " London ",
                "contract_start_date": "2022-07-15",
                "contract_end_date": "",
                "annual_contract_value": "1800000",
                "status": " active ",
            },
        ]
    )

    from backend.app.etl.transformers import (
        transform_client_records,
    )

    records = transform_client_records(df)

    assert records[0]["client_id"] == "CLI001"
    assert records[0]["company_name"] == "Acme Corp"
    assert records[0]["contract_start_date"] == date(2023, 3, 1)
    assert records[0]["contract_end_date"] == date(2025, 3, 1)
    assert records[0]["annual_contract_value"] == 2500000

    assert records[1]["client_id"] == "CLI002"
    assert records[1]["contract_end_date"] is None


def test_process_client_csv(tmp_path):

    csv_file = tmp_path / "clients.csv"

    csv_file.write_text(
        "client_id,company_name,client_name,industry,contact_person,"
        "email,location,contract_start_date,contract_end_date,"
        "annual_contract_value,status\n"
        "CLI001,Acme Corp,Widget Inc.,Retail,Jane Doe,"
        "jane.doe@example.com,New York,2023-03-01,2025-03-01,"
        "2500000,active\n"
    )

    from backend.app.etl.pipeline import process_client_csv

    records = process_client_csv(csv_file)

    assert len(records) == 1
    assert records[0]["client_id"] == "CLI001"
    assert records[0]["company_name"] == "Acme Corp"
    assert records[0]["contract_end_date"] == date(2025, 3, 1)
    assert records[0]["annual_contract_value"] == 2500000


def _client_record(client_id, company_name, **overrides):
    record = {
        "client_id": client_id,
        "company_name": company_name,
        "client_name": "Test Client",
        "industry": "Test",
        "contact_person": "Test Contact",
        "email": f"{client_id.lower()}@example.com",
        "location": "Test City",
        "contract_start_date": date(2024, 1, 1),
        "contract_end_date": None,
        "annual_contract_value": 100000,
        "status": "active",
    }
    record.update(overrides)
    return record


def test_load_clients_creates_new_client():
    db = SessionLocal()

    company = _create_test_company(db, "ClientLoader")
    client_id = "CLI_ETL_TEST_LOADER"

    try:
        records = [_client_record(client_id, company.name)]

        loaded = load_clients(db, records)

        assert loaded == 1

        client = (
            db.query(Client)
            .filter(Client.client_id == client_id)
            .first()
        )

        assert client is not None
        assert client.company_id == company.id
    finally:
        db.query(Client).filter(
            Client.client_id == client_id
        ).delete()
        db.delete(company)
        db.commit()
        db.close()


def test_load_clients_is_idempotent():
    db = SessionLocal()

    company = _create_test_company(db, "ClientIdempotent")
    client_id = "CLI_ETL_TEST_IDEMPOTENT"

    try:
        records = [_client_record(client_id, company.name)]

        first_load = load_clients(db, records)
        second_load = load_clients(db, records)

        assert first_load == 1
        assert second_load == 0

        clients = (
            db.query(Client)
            .filter(Client.client_id == client_id)
            .all()
        )

        assert len(clients) == 1
    finally:
        db.query(Client).filter(
            Client.client_id == client_id
        ).delete()
        db.delete(company)
        db.commit()
        db.close()


def test_load_clients_missing_company_raises():
    db = SessionLocal()

    client_id = "CLI_ETL_TEST_MISSING_COMPANY"

    try:
        records = [
            _client_record(client_id, "__NoSuchCompany__")
        ]

        with pytest.raises(ValueError):
            load_clients(db, records)

        client = (
            db.query(Client)
            .filter(Client.client_id == client_id)
            .first()
        )

        assert client is None
    finally:
        db.rollback()
        db.close()


def test_load_clients_ambiguous_company_raises():
    """Client has no further scoping key beyond company name, so a
    duplicate company name must be rejected explicitly, not guessed."""
    db = SessionLocal()

    name = "__ETLClientTestAmbiguousCo__"

    company_a = Company(
        name=name,
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    company_b = Company(
        name=name,
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add_all([company_a, company_b])
    db.commit()

    client_id = "CLI_ETL_TEST_AMBIGUOUS_COMPANY"

    try:
        records = [_client_record(client_id, name)]

        with pytest.raises(ValueError):
            load_clients(db, records)

        client = (
            db.query(Client)
            .filter(Client.client_id == client_id)
            .first()
        )

        assert client is None
    finally:
        db.delete(company_a)
        db.delete(company_b)
        db.commit()
        db.close()


def test_transform_project_records():

    df = pd.DataFrame(
        [
            {
                "project_id": " PRJ001 ",
                "company_name": " Acme Corp ",
                "client_id": " CLI001 ",
                "project_name": " Brand Relaunch ",
                "description": " Full-funnel campaign. ",
                "project_type": " Brand Strategy ",
                "status": " active ",
                "start_date": "2023-04-01",
                "end_date": "2024-03-31",
                "budget": "850000",
            },
            {
                "project_id": " PRJ002 ",
                "company_name": " Acme Corp ",
                "client_id": " CLI002 ",
                "project_name": " Digital Rollout ",
                "description": None,
                "project_type": " Digital Transformation ",
                "status": " planned ",
                "start_date": "2024-01-15",
                "end_date": "",
                "budget": "620000",
            },
        ]
    )

    from backend.app.etl.transformers import (
        transform_project_records,
    )

    records = transform_project_records(df)

    assert records[0]["project_id"] == "PRJ001"
    assert records[0]["company_name"] == "Acme Corp"
    assert records[0]["client_id"] == "CLI001"
    assert records[0]["description"] == "Full-funnel campaign."
    assert records[0]["start_date"] == date(2023, 4, 1)
    assert records[0]["end_date"] == date(2024, 3, 31)
    assert records[0]["budget"] == 850000

    assert records[1]["description"] is None
    assert records[1]["end_date"] is None


def test_process_project_csv(tmp_path):

    csv_file = tmp_path / "projects.csv"

    csv_file.write_text(
        "project_id,company_name,client_id,project_name,description,"
        "project_type,status,start_date,end_date,budget\n"
        "PRJ001,Acme Corp,CLI001,Brand Relaunch,Full-funnel campaign.,"
        "Brand Strategy,active,2023-04-01,2024-03-31,850000\n"
    )

    from backend.app.etl.pipeline import process_project_csv

    records = process_project_csv(csv_file)

    assert len(records) == 1
    assert records[0]["project_id"] == "PRJ001"
    assert records[0]["client_id"] == "CLI001"
    assert records[0]["end_date"] == date(2024, 3, 31)
    assert records[0]["budget"] == 850000


def _create_test_company_and_client(db, suffix):
    company = _create_test_company(db, suffix)

    client = Client(
        client_id=f"CLI_ETL_TEST_{suffix}",
        company_id=company.id,
        client_name="Test Client",
        industry="Test",
        contact_person="Test Contact",
        email=f"etl.test.client.{suffix.lower()}@example.com",
        location="Test City",
        contract_start_date=date(2024, 1, 1),
        contract_end_date=None,
        annual_contract_value=100000,
        status="active",
    )
    db.add(client)
    db.commit()
    db.refresh(client)

    return company, client


def _project_record(project_id, company_name, client_business_id, **overrides):
    record = {
        "project_id": project_id,
        "company_name": company_name,
        "client_id": client_business_id,
        "project_name": "Test Project",
        "description": "Test project description",
        "project_type": "Test",
        "status": "planned",
        "start_date": date(2024, 1, 1),
        "end_date": None,
        "budget": 100000,
    }
    record.update(overrides)
    return record


def test_resolve_client_id_success():
    db = SessionLocal()

    company, client = _create_test_company_and_client(
        db, "ResolveClient"
    )

    try:
        resolved_id = resolve_client_id(db, client.client_id)

        assert resolved_id == client.id
    finally:
        db.delete(client)
        db.delete(company)
        db.commit()
        db.close()


def test_resolve_client_id_missing():
    db = SessionLocal()

    try:
        with pytest.raises(ValueError):
            resolve_client_id(db, "__NoSuchClient__")
    finally:
        db.close()


def test_load_projects_creates_new_project():
    db = SessionLocal()

    company, client = _create_test_company_and_client(
        db, "ProjectLoader"
    )
    project_id = "PRJ_ETL_TEST_LOADER"

    try:
        records = [
            _project_record(project_id, company.name, client.client_id)
        ]

        loaded = load_projects(db, records)

        assert loaded == 1

        project = (
            db.query(Project)
            .filter(Project.project_id == project_id)
            .first()
        )

        assert project is not None
        assert project.company_id == company.id
        assert project.client_id == client.id
    finally:
        db.query(Project).filter(
            Project.project_id == project_id
        ).delete()
        db.delete(client)
        db.delete(company)
        db.commit()
        db.close()


def test_load_projects_is_idempotent():
    db = SessionLocal()

    company, client = _create_test_company_and_client(
        db, "ProjectIdempotent"
    )
    project_id = "PRJ_ETL_TEST_IDEMPOTENT"

    try:
        records = [
            _project_record(project_id, company.name, client.client_id)
        ]

        first_load = load_projects(db, records)
        second_load = load_projects(db, records)

        assert first_load == 1
        assert second_load == 0

        projects = (
            db.query(Project)
            .filter(Project.project_id == project_id)
            .all()
        )

        assert len(projects) == 1
    finally:
        db.query(Project).filter(
            Project.project_id == project_id
        ).delete()
        db.delete(client)
        db.delete(company)
        db.commit()
        db.close()


def test_load_projects_missing_client_raises():
    db = SessionLocal()

    company = _create_test_company(db, "ProjectMissingClient")
    project_id = "PRJ_ETL_TEST_MISSING_CLIENT"

    try:
        records = [
            _project_record(
                project_id, company.name, "__NoSuchClient__"
            )
        ]

        with pytest.raises(ValueError):
            load_projects(db, records)

        project = (
            db.query(Project)
            .filter(Project.project_id == project_id)
            .first()
        )

        assert project is None
    finally:
        db.rollback()
        db.delete(company)
        db.commit()
        db.close()


def test_load_projects_ambiguous_company_raises():
    db = SessionLocal()

    name = "__ETLProjectTestAmbiguousCo__"

    company_a = Company(
        name=name,
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    company_b = Company(
        name=name,
        industry="Test",
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add_all([company_a, company_b])
    db.commit()

    client = Client(
        client_id="CLI_ETL_TEST_PROJECT_AMBIGUOUS",
        company_id=company_a.id,
        client_name="Test Client",
        industry="Test",
        contact_person="Test Contact",
        email="etl.test.project.ambiguous@example.com",
        location="Test City",
        contract_start_date=date(2024, 1, 1),
        contract_end_date=None,
        annual_contract_value=100000,
        status="active",
    )
    db.add(client)
    db.commit()
    db.refresh(client)

    project_id = "PRJ_ETL_TEST_AMBIGUOUS_COMPANY"

    try:
        records = [
            _project_record(project_id, name, client.client_id)
        ]

        with pytest.raises(ValueError):
            load_projects(db, records)

        project = (
            db.query(Project)
            .filter(Project.project_id == project_id)
            .first()
        )

        assert project is None
    finally:
        db.delete(client)
        db.delete(company_a)
        db.delete(company_b)
        db.commit()
        db.close()


def test_transform_campaign_records():

    df = pd.DataFrame(
        [
            {
                "campaign_id": " CMP001 ",
                "project_id": " PRJ001 ",
                "campaign_name": " Social Launch ",
                "campaign_type": " Social Media ",
                "status": " active ",
                "start_date": "2023-04-15",
                "end_date": "2024-03-31",
                "budget": "250000",
                "revenue_generated": "410000",
            },
            {
                "campaign_id": " CMP002 ",
                "project_id": " PRJ002 ",
                "campaign_name": " Content Series ",
                "campaign_type": " Content Marketing ",
                "status": " planned ",
                "start_date": "2024-02-01",
                "end_date": "",
                "budget": "150000",
                "revenue_generated": "0",
            },
        ]
    )

    from backend.app.etl.transformers import (
        transform_campaign_records,
    )

    records = transform_campaign_records(df)

    assert records[0]["campaign_id"] == "CMP001"
    assert records[0]["project_id"] == "PRJ001"
    assert records[0]["start_date"] == date(2023, 4, 15)
    assert records[0]["end_date"] == date(2024, 3, 31)
    assert records[0]["budget"] == 250000
    assert records[0]["revenue_generated"] == 410000

    assert records[1]["end_date"] is None
    assert records[1]["revenue_generated"] == 0


def test_process_campaign_csv(tmp_path):

    csv_file = tmp_path / "campaigns.csv"

    csv_file.write_text(
        "campaign_id,project_id,campaign_name,campaign_type,status,"
        "start_date,end_date,budget,revenue_generated\n"
        "CMP001,PRJ001,Social Launch,Social Media,active,"
        "2023-04-15,2024-03-31,250000,410000\n"
    )

    from backend.app.etl.pipeline import process_campaign_csv

    records = process_campaign_csv(csv_file)

    assert len(records) == 1
    assert records[0]["campaign_id"] == "CMP001"
    assert records[0]["project_id"] == "PRJ001"
    assert records[0]["end_date"] == date(2024, 3, 31)
    assert records[0]["revenue_generated"] == 410000


def _create_test_project(db, suffix):
    company, client = _create_test_company_and_client(db, suffix)

    project = Project(
        project_id=f"PRJ_ETL_TEST_{suffix}",
        company_id=company.id,
        client_id=client.id,
        project_name="Test Project",
        description="Test project description",
        project_type="Test",
        status="active",
        start_date=date(2024, 1, 1),
        end_date=None,
        budget=100000,
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    return company, client, project


def _campaign_record(campaign_id, project_business_id, **overrides):
    record = {
        "campaign_id": campaign_id,
        "project_id": project_business_id,
        "campaign_name": "Test Campaign",
        "campaign_type": "Test",
        "status": "planned",
        "start_date": date(2024, 1, 1),
        "end_date": None,
        "budget": 50000,
        "revenue_generated": 0,
    }
    record.update(overrides)
    return record


def test_resolve_project_id_success():
    db = SessionLocal()

    company, client, project = _create_test_project(
        db, "ResolveProject"
    )

    try:
        resolved_id = resolve_project_id(db, project.project_id)

        assert resolved_id == project.id
    finally:
        db.delete(project)
        db.delete(client)
        db.delete(company)
        db.commit()
        db.close()


def test_resolve_project_id_missing():
    db = SessionLocal()

    try:
        with pytest.raises(ValueError):
            resolve_project_id(db, "__NoSuchProject__")
    finally:
        db.close()


def test_load_campaigns_creates_new_campaign():
    db = SessionLocal()

    company, client, project = _create_test_project(
        db, "CampaignLoader"
    )
    campaign_id = "CMP_ETL_TEST_LOADER"

    try:
        records = [
            _campaign_record(campaign_id, project.project_id)
        ]

        loaded = load_campaigns(db, records)

        assert loaded == 1

        campaign = (
            db.query(Campaign)
            .filter(Campaign.campaign_id == campaign_id)
            .first()
        )

        assert campaign is not None
        assert campaign.project_id == project.id
    finally:
        db.query(Campaign).filter(
            Campaign.campaign_id == campaign_id
        ).delete()
        db.delete(project)
        db.delete(client)
        db.delete(company)
        db.commit()
        db.close()


def test_load_campaigns_is_idempotent():
    db = SessionLocal()

    company, client, project = _create_test_project(
        db, "CampaignIdempotent"
    )
    campaign_id = "CMP_ETL_TEST_IDEMPOTENT"

    try:
        records = [
            _campaign_record(campaign_id, project.project_id)
        ]

        first_load = load_campaigns(db, records)
        second_load = load_campaigns(db, records)

        assert first_load == 1
        assert second_load == 0

        campaigns = (
            db.query(Campaign)
            .filter(Campaign.campaign_id == campaign_id)
            .all()
        )

        assert len(campaigns) == 1
    finally:
        db.query(Campaign).filter(
            Campaign.campaign_id == campaign_id
        ).delete()
        db.delete(project)
        db.delete(client)
        db.delete(company)
        db.commit()
        db.close()


def test_load_campaigns_missing_project_raises():
    db = SessionLocal()

    campaign_id = "CMP_ETL_TEST_MISSING_PROJECT"

    try:
        records = [
            _campaign_record(campaign_id, "__NoSuchProject__")
        ]

        with pytest.raises(ValueError):
            load_campaigns(db, records)

        campaign = (
            db.query(Campaign)
            .filter(Campaign.campaign_id == campaign_id)
            .first()
        )

        assert campaign is None
    finally:
        db.rollback()
        db.close()


def test_transform_business_kpi_records():

    df = pd.DataFrame(
        [
            {
                "metric_name": " Revenue ",
                "metric_value": "125000000",
                "unit": " USD ",
                "year": "2024",
                "department_name": " Publicis Communications ",
                "company_name": " Publicis Groupe ",
            }
        ]
    )

    from backend.app.etl.transformers import (
        transform_business_kpi_records,
    )

    records = transform_business_kpi_records(df)

    assert records[0]["metric_name"] == "Revenue"
    assert records[0]["unit"] == "USD"
    assert records[0]["department_name"] == "Publicis Communications"
    assert records[0]["company_name"] == "Publicis Groupe"
    assert records[0]["metric_value"] == 125000000
    assert records[0]["year"] == 2024


def test_process_business_kpi_csv(tmp_path):

    csv_file = tmp_path / "business_kpis.csv"

    csv_file.write_text(
        "metric_name,metric_value,unit,year,department_name,"
        "company_name\n"
        "Revenue,125000000,USD,2024,Publicis Communications,"
        "Publicis Groupe\n"
    )

    from backend.app.etl.pipeline import process_business_kpi_csv

    records = process_business_kpi_csv(csv_file)

    assert len(records) == 1
    assert records[0]["metric_name"] == "Revenue"
    assert records[0]["metric_value"] == 125000000
    assert records[0]["year"] == 2024


def _business_kpi_record(company_name, department_name, **overrides):
    record = {
        "metric_name": "Test Metric",
        "metric_value": 100.0,
        "unit": "count",
        "year": 2024,
        "department_name": department_name,
        "company_name": company_name,
    }
    record.update(overrides)
    return record


def test_load_business_kpis_creates_new_kpi():
    db = SessionLocal()

    company, department = _create_test_company_and_department(
        db, "KPILoader"
    )

    try:
        records = [
            _business_kpi_record(company.name, department.name)
        ]

        loaded = load_business_kpis(db, records)

        assert loaded == 1

        kpi = (
            db.query(BusinessKPI)
            .filter(BusinessKPI.department_id == department.id)
            .first()
        )

        assert kpi is not None
        assert kpi.metric_name == "Test Metric"
        assert kpi.metric_value == 100.0
        assert kpi.unit == "count"
        assert kpi.year == 2024
    finally:
        db.query(BusinessKPI).filter(
            BusinessKPI.department_id == department.id
        ).delete()
        db.delete(department)
        db.delete(company)
        db.commit()
        db.close()


def test_load_business_kpis_is_idempotent():
    db = SessionLocal()

    company, department = _create_test_company_and_department(
        db, "KPIIdempotent"
    )

    try:
        records = [
            _business_kpi_record(company.name, department.name)
        ]

        first_load = load_business_kpis(db, records)
        second_load = load_business_kpis(db, records)

        assert first_load == 1
        assert second_load == 0

        kpis = (
            db.query(BusinessKPI)
            .filter(BusinessKPI.department_id == department.id)
            .all()
        )

        assert len(kpis) == 1
    finally:
        db.query(BusinessKPI).filter(
            BusinessKPI.department_id == department.id
        ).delete()
        db.delete(department)
        db.delete(company)
        db.commit()
        db.close()


def test_load_business_kpis_same_metric_different_year_not_skipped():
    db = SessionLocal()

    company, department = _create_test_company_and_department(
        db, "KPIDifferentYear"
    )

    try:
        records = [
            _business_kpi_record(
                company.name, department.name, year=2023
            ),
            _business_kpi_record(
                company.name, department.name, year=2024
            ),
        ]

        loaded = load_business_kpis(db, records)

        assert loaded == 2

        kpis = (
            db.query(BusinessKPI)
            .filter(BusinessKPI.department_id == department.id)
            .all()
        )

        assert len(kpis) == 2
        assert {kpi.year for kpi in kpis} == {2023, 2024}
    finally:
        db.query(BusinessKPI).filter(
            BusinessKPI.department_id == department.id
        ).delete()
        db.delete(department)
        db.delete(company)
        db.commit()
        db.close()


def test_load_business_kpis_missing_department_raises():
    db = SessionLocal()

    try:
        records = [
            _business_kpi_record(
                "__NoSuchCompany__", "__NoSuchDepartment__"
            )
        ]

        with pytest.raises(ValueError):
            load_business_kpis(db, records)
    finally:
        db.rollback()
        db.close()