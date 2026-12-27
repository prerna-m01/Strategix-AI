from sqlalchemy.orm import Session

from backend.app.core.currency import DEFAULT_CURRENCY
from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project
from backend.app.repositories.business_kpi_repository import (
    BusinessKPIRepository,
)
from backend.app.repositories.campaign_repository import CampaignRepository
from backend.app.repositories.client_repository import ClientRepository
from backend.app.repositories.company_repository import CompanyRepository
from backend.app.repositories.department_repository import (
    DepartmentRepository,
)
from backend.app.repositories.employee_repository import EmployeeRepository
from backend.app.repositories.project_repository import ProjectRepository


def resolve_company_id(db: Session, company_name: str) -> int:
    companies = CompanyRepository(db).get_all_by_name(company_name)

    if not companies:
        raise ValueError(
            f"Company not found: {company_name}"
        )

    if len(companies) > 1:
        raise ValueError(
            f"Ambiguous company name: {company_name} "
            f"matches {len(companies)} companies"
        )

    return companies[0].id


def resolve_client_id(db: Session, client_business_id: str) -> int:
    client = ClientRepository(db).get_by_client_id(client_business_id)

    if not client:
        raise ValueError(
            f"Client not found: {client_business_id}"
        )

    return client.id


def resolve_project_id(db: Session, project_business_id: str) -> int:
    project = ProjectRepository(db).get_by_project_id(project_business_id)

    if not project:
        raise ValueError(
            f"Project not found: {project_business_id}"
        )

    return project.id


def resolve_department_id(
    db: Session,
    department_name: str,
    company_name: str,
) -> int:
    company_id = resolve_company_id(db, company_name)

    departments = DepartmentRepository(db).get_by_name(department_name)

    matches = [
        department
        for department in departments
        if department.company_id == company_id
    ]

    if not matches:
        raise ValueError(
            f"Department not found: {department_name} "
            f"(company: {company_name})"
        )

    if len(matches) > 1:
        raise ValueError(
            f"Ambiguous department: {department_name} "
            f"matches {len(matches)} rows for company {company_name}"
        )

    return matches[0].id


def load_employees(
    db: Session,
    records: list[dict],
    company_name: str,
) -> int:
    repository = EmployeeRepository(db)

    employees = []
    seen_employee_ids = set()

    for record in records:
        if record["employee_id"] in seen_employee_ids:
            continue

        existing = repository.get_by_employee_code(
            record["employee_id"]
        )

        if existing:
            continue

        seen_employee_ids.add(record["employee_id"])

        department_id = resolve_department_id(
            db, record["department"], company_name
        )

        employees.append(
            Employee(
                employee_id=record["employee_id"],
                full_name=record["full_name"],
                email=record["email"],
                department_id=department_id,
                job_title=record["job_title"],
                location=record["location"],
                employment_type=record["employment_type"],
                hire_date=record["hire_date"],
                annual_salary=record["annual_salary"],
                currency=record.get("currency", DEFAULT_CURRENCY),
            )
        )

    if not employees:
        return 0

    db.add_all(employees)
    db.commit()

    return len(employees)


def load_companies(
    db: Session,
    records: list[dict],
) -> int:
    repository = CompanyRepository(db)

    companies = []
    seen_names = set()

    for record in records:
        name_key = record["name"].casefold()

        if name_key in seen_names:
            continue

        existing = repository.get_by_name(record["name"])

        if existing:
            continue

        seen_names.add(name_key)

        companies.append(
            Company(
                name=record["name"],
                industry=record["industry"],
                headquarters=record["headquarters"],
                ceo=record["ceo"],
            )
        )

    if not companies:
        return 0

    db.add_all(companies)
    db.commit()

    return len(companies)


def load_departments(
    db: Session,
    records: list[dict],
) -> int:
    repository = DepartmentRepository(db)

    departments = []
    seen_keys = set()

    for record in records:
        company_id = resolve_company_id(
            db, record["company_name"]
        )

        batch_key = (record["name"], company_id)

        if batch_key in seen_keys:
            continue

        existing = repository.get_by_name(record["name"])

        already_loaded = any(
            department.company_id == company_id
            for department in existing
        )

        if already_loaded:
            continue

        seen_keys.add(batch_key)

        departments.append(
            Department(
                name=record["name"],
                description=record["description"],
                company_id=company_id,
            )
        )

    if not departments:
        return 0

    db.add_all(departments)
    db.commit()

    return len(departments)


def load_clients(
    db: Session,
    records: list[dict],
) -> int:
    repository = ClientRepository(db)

    clients = []
    seen_client_ids = set()

    for record in records:
        if record["client_id"] in seen_client_ids:
            continue

        existing = repository.get_by_client_id(record["client_id"])

        if existing:
            continue

        seen_client_ids.add(record["client_id"])

        company_id = resolve_company_id(
            db, record["company_name"]
        )

        clients.append(
            Client(
                client_id=record["client_id"],
                company_id=company_id,
                client_name=record["client_name"],
                industry=record["industry"],
                contact_person=record["contact_person"],
                email=record["email"],
                location=record["location"],
                contract_start_date=record["contract_start_date"],
                contract_end_date=record["contract_end_date"],
                annual_contract_value=record["annual_contract_value"],
                currency=record.get("currency", DEFAULT_CURRENCY),
                status=record["status"],
            )
        )

    if not clients:
        return 0

    db.add_all(clients)
    db.commit()

    return len(clients)


def load_projects(
    db: Session,
    records: list[dict],
) -> int:
    repository = ProjectRepository(db)

    projects = []
    seen_project_ids = set()

    for record in records:
        if record["project_id"] in seen_project_ids:
            continue

        existing = repository.get_by_project_id(record["project_id"])

        if existing:
            continue

        seen_project_ids.add(record["project_id"])

        company_id = resolve_company_id(
            db, record["company_name"]
        )

        client_id = resolve_client_id(
            db, record["client_id"]
        )

        projects.append(
            Project(
                project_id=record["project_id"],
                company_id=company_id,
                client_id=client_id,
                project_name=record["project_name"],
                description=record["description"],
                project_type=record["project_type"],
                status=record["status"],
                start_date=record["start_date"],
                end_date=record["end_date"],
                budget=record["budget"],
                currency=record.get("currency", DEFAULT_CURRENCY),
            )
        )

    if not projects:
        return 0

    db.add_all(projects)
    db.commit()

    return len(projects)


def load_campaigns(
    db: Session,
    records: list[dict],
) -> int:
    repository = CampaignRepository(db)

    campaigns = []
    seen_campaign_ids = set()

    for record in records:
        if record["campaign_id"] in seen_campaign_ids:
            continue

        existing = repository.get_by_campaign_id(record["campaign_id"])

        if existing:
            continue

        seen_campaign_ids.add(record["campaign_id"])

        project_id = resolve_project_id(
            db, record["project_id"]
        )

        campaigns.append(
            Campaign(
                campaign_id=record["campaign_id"],
                project_id=project_id,
                campaign_name=record["campaign_name"],
                campaign_type=record["campaign_type"],
                status=record["status"],
                start_date=record["start_date"],
                end_date=record["end_date"],
                budget=record["budget"],
                revenue_generated=record["revenue_generated"],
                currency=record.get("currency", DEFAULT_CURRENCY),
            )
        )

    if not campaigns:
        return 0

    db.add_all(campaigns)
    db.commit()

    return len(campaigns)


def load_business_kpis(
    db: Session,
    records: list[dict],
) -> int:
    repository = BusinessKPIRepository(db)

    kpis = []
    seen_keys = set()

    for record in records:
        department_id = resolve_department_id(
            db, record["department_name"], record["company_name"]
        )

        batch_key = (
            department_id,
            record["metric_name"],
            record["year"],
        )

        if batch_key in seen_keys:
            continue

        existing = repository.get_by_department(department_id)

        already_loaded = any(
            kpi.metric_name == record["metric_name"]
            and kpi.year == record["year"]
            for kpi in existing
        )

        if already_loaded:
            continue

        seen_keys.add(batch_key)

        kpis.append(
            BusinessKPI(
                metric_name=record["metric_name"],
                metric_value=record["metric_value"],
                unit=record["unit"],
                year=record["year"],
                department_id=department_id,
            )
        )

    if not kpis:
        return 0

    db.add_all(kpis)
    db.commit()

    return len(kpis)