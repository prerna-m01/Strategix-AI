from pydantic import BaseModel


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
    roi_percent: float | None


class ClientProjectSummaryResponse(BaseModel):
    client_id: int
    client_code: str
    client_name: str
    project_count: int
    total_project_budget: float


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
