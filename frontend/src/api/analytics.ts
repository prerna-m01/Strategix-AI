import { apiDownload, apiFetch } from './client'
import type {
  Alert,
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

export const getHeadcountByDepartment = () =>
  apiFetch<HeadcountByDepartment[]>(
    '/analytics/headcount-by-department',
  )

export const getAverageSalaryByDepartment = () =>
  apiFetch<AverageSalaryByDepartment[]>(
    '/analytics/average-salary-by-department',
  )

export const getProjectCountsByStatus = () =>
  apiFetch<ProjectCountByStatus[]>(
    '/analytics/project-counts-by-status',
  )

export const getProjectCountsByCompany = () =>
  apiFetch<ProjectCountByCompany[]>(
    '/analytics/project-counts-by-company',
  )

export const getCampaignBudgetVsRevenue = () =>
  apiFetch<CampaignBudgetVsRevenue[]>(
    '/analytics/campaign-budget-vs-revenue',
  )

export const getClientProjectSummary = () =>
  apiFetch<ClientProjectSummary[]>(
    '/analytics/client-project-summary',
  )

export const getDepartmentKPILatest = () =>
  apiFetch<DepartmentKPI[]>('/analytics/department-kpi-latest')

export const getDepartmentKPIByYear = () =>
  apiFetch<DepartmentKPI[]>('/analytics/department-kpi-by-year')

export const getKPIYearlyAggregates = () =>
  apiFetch<KPIYearlyAggregate[]>(
    '/analytics/kpi-yearly-aggregates',
  )

export const getAlerts = () => apiFetch<Alert[]>('/analytics/alerts')

export const downloadExecutiveReport = () =>
  apiDownload('/analytics/executive-report', 'executive-report.md')
