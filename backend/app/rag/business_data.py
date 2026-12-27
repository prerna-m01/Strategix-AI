from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.currency import format_money
from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project
from backend.app.rag.loaders import Document

BUSINESS_DOC_ID = "database/business-data"
BUSINESS_DOC_TITLE = "Business data (live database)"


def _amount(value: float | None) -> str:
    if value is None:
        return "not recorded"
    return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.2f}"


def _period(start, end) -> str:
    return f"from {start} to {end}" if end else f"from {start} (no end date)"


def build_business_document(db: Session) -> Document | None:
    """Renders the business tables as a markdown document, one section
    per company and entity type and one line per record, so the
    knowledge base can quote real records verbatim.

    Read-only. Every sentence is a direct restatement of stored column
    values; nothing is inferred or aggregated beyond simple counts.
    Individual salaries are left out on purpose. Returns None when
    there are no companies.
    """
    companies = db.scalars(select(Company).order_by(Company.id)).all()
    if not companies:
        return None

    departments = db.scalars(select(Department).order_by(Department.id)).all()
    employees = db.scalars(select(Employee).order_by(Employee.id)).all()
    clients = db.scalars(select(Client).order_by(Client.id)).all()
    projects = db.scalars(select(Project).order_by(Project.id)).all()
    campaigns = db.scalars(select(Campaign).order_by(Campaign.id)).all()
    kpis = db.scalars(
        select(BusinessKPI).order_by(BusinessKPI.year, BusinessKPI.id)
    ).all()

    departments_by_company = defaultdict(list)
    for department in departments:
        departments_by_company[department.company_id].append(department)
    department_by_id = {department.id: department for department in departments}
    employees_by_department = defaultdict(list)
    for employee in employees:
        employees_by_department[employee.department_id].append(employee)
    client_by_id = {client.id: client for client in clients}
    project_by_id = {project.id: project for project in projects}

    lines: list[str] = []
    for company in companies:
        name = company.name
        company_departments = departments_by_company[company.id]
        department_ids = {department.id for department in company_departments}
        company_clients = [c for c in clients if c.company_id == company.id]
        company_projects = [p for p in projects if p.company_id == company.id]
        company_project_ids = {project.id for project in company_projects}
        company_campaigns = [c for c in campaigns if c.project_id in company_project_ids]
        company_kpis = [k for k in kpis if k.department_id in department_ids]
        company_employees = [
            e for d in company_departments for e in employees_by_department[d.id]
        ]

        lines += [
            f"# {name}",
            f"{name} operates in the {company.industry} industry.",
            f"{name} is headquartered in {company.headquarters}.",
            f"The CEO of {name} is {company.ceo}.",
            (
                f"{name} has {len(company_departments)} departments, "
                f"{len(company_employees)} employees, {len(company_clients)} clients, "
                f"{len(company_projects)} projects and {len(company_campaigns)} "
                "campaigns recorded in the database."
            ),
        ]

        if company_departments:
            lines.append("## Departments")
            lines.append(
                f"{name} departments: "
                + ", ".join(d.name for d in company_departments)
                + "."
            )
            for department in company_departments:
                headcount = len(employees_by_department[department.id])
                description = (department.description or "").strip()
                lines.append(
                    f"Department {department.name} ({name}): {headcount} employee(s) "
                    f"recorded. {description}"
                )

        if company_employees:
            lines.append("## Employees")
            for employee in company_employees:
                department = department_by_id[employee.department_id]
                lines.append(
                    f"Employee {employee.full_name} ({employee.employee_id}): "
                    f"{employee.job_title} in the {department.name} department; "
                    f"based in {employee.location}; {employee.employment_type}; "
                    f"hired {employee.hire_date}."
                )

        if company_clients:
            lines.append("## Clients")
            for client in company_clients:
                lines.append(
                    f"Client {client.client_name} ({client.client_id}): "
                    f"{client.industry} client of {name}; status {client.status}; "
                    f"based in {client.location}; contact {client.contact_person}; "
                    f"annual contract value {format_money(client.annual_contract_value, client.currency)}; "
                    f"contract {_period(client.contract_start_date, client.contract_end_date)}."
                )

        if company_projects:
            lines.append("## Projects")
            for project in company_projects:
                client = client_by_id.get(project.client_id)
                client_name = client.client_name if client else "an unknown client"
                description = (project.description or "").strip()
                lines.append(
                    f"Project {project.project_name} ({project.project_id}): "
                    f"{project.project_type} project for client {client_name}; "
                    f"status {project.status}; budget {format_money(project.budget, project.currency)}; "
                    f"running {_period(project.start_date, project.end_date)}. "
                    f"{description}".rstrip()
                )

        if company_campaigns:
            lines.append("## Campaigns")
            for campaign in company_campaigns:
                project = project_by_id.get(campaign.project_id)
                project_name = project.project_name if project else "an unknown project"
                lines.append(
                    f"Campaign {campaign.campaign_name} ({campaign.campaign_id}): "
                    f"{campaign.campaign_type} campaign for the {project_name} "
                    f"project; status {campaign.status}; budget "
                    f"{format_money(campaign.budget, campaign.currency)}; revenue generated "
                    f"{format_money(campaign.revenue_generated, campaign.currency)}; running "
                    f"{_period(campaign.start_date, campaign.end_date)}."
                )

        if company_kpis:
            lines.append("## Business KPIs")
            for kpi in company_kpis:
                department = department_by_id[kpi.department_id]
                lines.append(
                    f"KPI {kpi.metric_name} for {department.name} ({name}) in "
                    f"{kpi.year}: {_amount(kpi.metric_value)} {kpi.unit}."
                )

    return Document(
        doc_id=BUSINESS_DOC_ID,
        # Shown to users as the citation source, so it reads as a name
        # rather than a file path.
        source_path=BUSINESS_DOC_TITLE,
        title=BUSINESS_DOC_TITLE,
        # Blank lines keep every record its own passage line (single
        # newlines would be joined as one wrapped paragraph).
        text="\n\n".join(lines),
    )
