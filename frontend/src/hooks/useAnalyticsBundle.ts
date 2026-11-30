import {
  getAverageSalaryByDepartment,
  getCampaignBudgetVsRevenue,
  getClientProjectSummary,
  getDepartmentKPIByYear,
  getDepartmentKPILatest,
  getHeadcountByDepartment,
  getKPIYearlyAggregates,
  getProjectCountsByCompany,
  getProjectCountsByStatus,
} from '../api/analytics'
import { useApiData } from './useAnalyticsData'

/** All nine analytics endpoints, each with independent state. */
export function useAnalyticsBundle() {
  const sections = {
    headcount: useApiData(getHeadcountByDepartment),
    averageSalary: useApiData(getAverageSalaryByDepartment),
    projectsByStatus: useApiData(getProjectCountsByStatus),
    projectsByCompany: useApiData(getProjectCountsByCompany),
    campaigns: useApiData(getCampaignBudgetVsRevenue),
    clients: useApiData(getClientProjectSummary),
    kpiLatest: useApiData(getDepartmentKPILatest),
    kpiByYear: useApiData(getDepartmentKPIByYear),
    kpiYearlyAggregates: useApiData(getKPIYearlyAggregates),
  }

  const all = Object.values(sections)
  const loading = all.some((section) => section.loading)
  const updated = all
    .map((section) => section.lastUpdated)
    .filter((value): value is Date => value !== null)
  const lastUpdated =
    updated.length > 0
      ? new Date(Math.min(...updated.map((value) => value.getTime())))
      : null

  return {
    ...sections,
    loading,
    lastUpdated,
    reloadAll: () => all.forEach((section) => section.reload()),
  }
}
