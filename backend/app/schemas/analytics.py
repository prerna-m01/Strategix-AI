from typing import Literal

from pydantic import BaseModel, ConfigDict


class HeadcountByDepartmentResponse(BaseModel):
    department_id: int
    department_name: str
    company_id: int
    company_name: str
    employee_count: int


class AverageSalaryByDepartmentResponse(BaseModel):
    department_id: int
    department_name: str
    employee_count: int
    average_salary: float
    currency: str


class ProjectCountByStatusResponse(BaseModel):
    status: str
    project_count: int


class ProjectCountByCompanyResponse(BaseModel):
    company_id: int
    company_name: str
    project_count: int


class CampaignBudgetVsRevenueResponse(BaseModel):
    campaign_id: int
    campaign_code: str
    campaign_name: str
    campaign_type: str
    status: str
    project_id: int
    project_name: str
    budget: float
    revenue_generated: float
    net_return: float
    currency: str
    roi_percent: float | None


class ClientProjectSummaryResponse(BaseModel):
    client_id: int
    client_code: str
    client_name: str
    project_count: int
    # Both null when the client's projects use several currencies.
    total_project_budget: float | None
    currency: str | None


class DepartmentKPIResponse(BaseModel):
    department_id: int
    department_name: str
    company_id: int
    company_name: str
    metric_name: str
    year: int
    metric_value: float
    unit: str


class KPIYearlyAggregateResponse(BaseModel):
    year: int
    metric_name: str
    unit: str
    data_points: int
    average_value: float
    min_value: float
    max_value: float


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rule: str
    rule_title: str
    kind: Literal["risk", "opportunity"]
    severity: Literal["high", "medium", "low"]
    title: str
    detail: str
    entity: Literal["campaigns", "clients", "kpis", "departments"]
    entity_id: int
