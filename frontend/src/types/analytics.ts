// Mirrors backend/app/schemas/analytics.py exactly. No calculation
// logic is duplicated here — these are pure response shapes.

export interface HeadcountByDepartment {
  department_id: number
  department_name: string
  company_id: number
  company_name: string
  employee_count: number
}

export interface AverageSalaryByDepartment {
  department_id: number
  department_name: string
  employee_count: number
  average_salary: number
  currency: string
}

export interface ProjectCountByStatus {
  status: string
  project_count: number
}

export interface ProjectCountByCompany {
  company_id: number
  company_name: string
  project_count: number
}

export interface CampaignBudgetVsRevenue {
  campaign_id: number
  campaign_code: string
  campaign_name: string
  campaign_type: string
  status: string
  project_id: number
  project_name: string
  budget: number
  revenue_generated: number
  net_return: number
  currency: string
  roi_percent: number | null
}

export interface ClientProjectSummary {
  client_id: number
  client_code: string
  client_name: string
  project_count: number
  /** Both null when the client's projects use several currencies. */
  total_project_budget: number | null
  currency: string | null
}

export interface DepartmentKPI {
  department_id: number
  department_name: string
  company_id: number
  company_name: string
  metric_name: string
  year: number
  metric_value: number
  unit: string
}

export interface KPIYearlyAggregate {
  year: number
  metric_name: string
  unit: string
  data_points: number
  average_value: number
  min_value: number
  max_value: number
}

export interface Alert {
  rule: string
  rule_title: string
  kind: 'risk' | 'opportunity'
  severity: 'high' | 'medium' | 'low'
  title: string
  detail: string
  /** Tab of the Company records page holding the record, and its id. */
  entity: 'campaigns' | 'clients' | 'kpis' | 'departments'
  entity_id: number
}
