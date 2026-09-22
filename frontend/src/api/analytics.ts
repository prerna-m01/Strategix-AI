import { apiFetch } from './client'
import type {
  AverageSalaryByDepartment,
  CampaignBudgetVsRevenue,
  ClientProjectSummary,
  DepartmentKPI,
  HeadcountByDepartment,
  KPIYearlyAggregate,
  ProjectCountByCompany,
  ProjectCountByStatus,
} from '../types/analytics'

// One function per existing backend/app/api/analytics.py endpoint.
// No business calculations happen here — every value is exactly what
// the API returned.

export const getHeadcountByDepartment = (token: string) =>
  apiFetch<HeadcountByDepartment[]>(
    '/analytics/headcount-by-department',
    token,
  )

export const getAverageSalaryByDepartment = (token: string) =>
  apiFetch<AverageSalaryByDepartment[]>(
    '/analytics/average-salary-by-department',
    token,
  )

export const getProjectCountsByStatus = (token: string) =>
  apiFetch<ProjectCountByStatus[]>(
    '/analytics/project-counts-by-status',
    token,
  )

export const getProjectCountsByCompany = (token: string) =>
  apiFetch<ProjectCountByCompany[]>(
    '/analytics/project-counts-by-company',
    token,
  )

export const getCampaignBudgetVsRevenue = (token: string) =>
  apiFetch<CampaignBudgetVsRevenue[]>(
    '/analytics/campaign-budget-vs-revenue',
    token,
  )

export const getClientProjectSummary = (token: string) =>
  apiFetch<ClientProjectSummary[]>(
    '/analytics/client-project-summary',
    token,
  )

export const getDepartmentKPILatest = (token: string) =>
  apiFetch<DepartmentKPI[]>('/analytics/department-kpi-latest', token)

export const getDepartmentKPIByYear = (token: string) =>
  apiFetch<DepartmentKPI[]>('/analytics/department-kpi-by-year', token)

export const getKPIYearlyAggregates = (token: string) =>
  apiFetch<KPIYearlyAggregate[]>(
    '/analytics/kpi-yearly-aggregates',
    token,
  )
