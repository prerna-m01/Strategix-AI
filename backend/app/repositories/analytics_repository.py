from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project


class AnalyticsRepository:
    """Read-only aggregation queries over the existing business schema.

    Every query groups/joins on surrogate primary keys (Company.id,
    Department.id, ...), never on natural-language columns like
    Company.name. This keeps results correct even though the
    `companies` table currently has 4 rows that share the literal name
    "Publicis Groupe": grouping by id keeps each company row (and its
    departments/clients/projects) separate, while the shared name is
    only ever selected for display, never used as a join/group key.
    """

    def __init__(self, db: Session):
        self.db = db

    def headcount_by_department(self):
        return (
            self.db.query(
                Department.id.label("department_id"),
                Department.name.label("department_name"),
                Company.id.label("company_id"),
                Company.name.label("company_name"),
                func.count(Employee.id).label("employee_count"),
            )
            .select_from(Department)
            .join(Company, Department.company_id == Company.id)
            .outerjoin(Employee, Employee.department_id == Department.id)
            .group_by(
                Department.id,
                Department.name,
                Company.id,
                Company.name,
            )
            .order_by(Department.id)
            .all()
        )

    def average_salary_by_department(self):
        return (
            self.db.query(
                Department.id.label("department_id"),
                Department.name.label("department_name"),
                func.count(Employee.id).label("employee_count"),
                func.avg(Employee.annual_salary).label("average_salary"),
                Employee.currency.label("currency"),
            )
            .select_from(Department)
            .join(Employee, Employee.department_id == Department.id)
            .group_by(Department.id, Department.name, Employee.currency)
            .order_by(Department.id, Employee.currency)
            .all()
        )

    def project_counts_by_status(self):
        return (
            self.db.query(
                Project.status.label("status"),
                func.count(Project.id).label("project_count"),
            )
            .group_by(Project.status)
            .order_by(Project.status)
            .all()
        )

    def project_counts_by_company(self):
        return (
            self.db.query(
                Company.id.label("company_id"),
                Company.name.label("company_name"),
                func.count(Project.id).label("project_count"),
            )
            .select_from(Company)
            .outerjoin(Project, Project.company_id == Company.id)
            .group_by(Company.id, Company.name)
            .order_by(Company.id)
            .all()
        )

    def campaign_budget_vs_revenue(self):
        return (
            self.db.query(
                Campaign.id.label("campaign_id"),
                Campaign.campaign_id.label("campaign_code"),
                Campaign.campaign_name.label("campaign_name"),
                Campaign.campaign_type.label("campaign_type"),
                Campaign.status.label("status"),
                Campaign.budget.label("budget"),
                Campaign.revenue_generated.label("revenue_generated"),
                Campaign.currency.label("currency"),
                Project.id.label("project_id"),
                Project.project_name.label("project_name"),
            )
            .select_from(Campaign)
            .join(Project, Campaign.project_id == Project.id)
            .order_by(Campaign.id)
            .all()
        )

    def client_project_summary(self):
        return (
            self.db.query(
                Client.id.label("client_id"),
                Client.client_id.label("client_code"),
                Client.client_name.label("client_name"),
                func.count(Project.id).label("project_count"),
                func.coalesce(
                    func.sum(Project.budget), 0
                ).label("total_project_budget"),
                Client.currency.label("client_currency"),
                func.count(func.distinct(Project.currency)).label("currency_count"),
                func.min(Project.currency).label("project_currency"),
            )
            .select_from(Client)
            .outerjoin(Project, Project.client_id == Client.id)
            .group_by(
                Client.id,
                Client.client_id,
                Client.client_name,
                Client.currency,
            )
            .order_by(Client.id)
            .all()
        )

    def department_kpi_history(self):
        return (
            self.db.query(
                BusinessKPI.id.label("kpi_id"),
                Department.id.label("department_id"),
                Department.name.label("department_name"),
                Company.id.label("company_id"),
                Company.name.label("company_name"),
                BusinessKPI.metric_name.label("metric_name"),
                BusinessKPI.year.label("year"),
                BusinessKPI.metric_value.label("metric_value"),
                BusinessKPI.unit.label("unit"),
            )
            .select_from(BusinessKPI)
            .join(Department, BusinessKPI.department_id == Department.id)
            .join(Company, Department.company_id == Company.id)
            .order_by(BusinessKPI.id)
            .all()
        )

    def kpi_yearly_aggregates(self):
        return (
            self.db.query(
                BusinessKPI.year.label("year"),
                BusinessKPI.metric_name.label("metric_name"),
                BusinessKPI.unit.label("unit"),
                func.count(BusinessKPI.id).label("data_points"),
                func.avg(BusinessKPI.metric_value).label(
                    "average_value"
                ),
                func.min(BusinessKPI.metric_value).label("min_value"),
                func.max(BusinessKPI.metric_value).label("max_value"),
            )
            .group_by(
                BusinessKPI.year,
                BusinessKPI.metric_name,
                BusinessKPI.unit,
            )
            .order_by(BusinessKPI.year, BusinessKPI.metric_name, BusinessKPI.unit)
            .all()
        )
