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
import { useAuth } from '../context/AuthContext'
import { useAnalyticsData } from '../hooks/useAnalyticsData'
import { AverageSalaryChart } from './charts/AverageSalaryChart'
import { CampaignBudgetVsRevenueChart } from './charts/CampaignBudgetVsRevenueChart'
import { HeadcountChart } from './charts/HeadcountChart'
import { KpiTrendCharts } from './charts/KpiTrendCharts'
import { ProjectByCompanyChart } from './charts/ProjectByCompanyChart'
import { ProjectStatusChart } from './charts/ProjectStatusChart'
import { SectionCard } from './SectionCard'
import { SummaryCards } from './SummaryCards'
import { CampaignTable } from './tables/CampaignTable'
import { ClientProjectTable } from './tables/ClientProjectTable'
import { DepartmentKpiTable } from './tables/DepartmentKpiTable'
import { KpiYearlyAggregateTable } from './tables/KpiYearlyAggregateTable'

export function Dashboard() {
  const { logout } = useAuth()

  const headcount = useAnalyticsData(getHeadcountByDepartment)
  const averageSalary = useAnalyticsData(getAverageSalaryByDepartment)
  const projectsByStatus = useAnalyticsData(getProjectCountsByStatus)
  const projectsByCompany = useAnalyticsData(getProjectCountsByCompany)
  const campaigns = useAnalyticsData(getCampaignBudgetVsRevenue)
  const clients = useAnalyticsData(getClientProjectSummary)
  const kpiLatest = useAnalyticsData(getDepartmentKPILatest)
  const kpiByYear = useAnalyticsData(getDepartmentKPIByYear)
  const kpiYearlyAggregates = useAnalyticsData(getKPIYearlyAggregates)

  return (
    <div className="min-h-screen bg-slate-50 pb-12">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
          <div>
            <h1 className="text-lg font-semibold text-slate-800">
              Strategix AI — Executive Dashboard
            </h1>
            <p className="text-sm text-slate-500">
              Business intelligence overview
            </p>
          </div>
          <button
            onClick={logout}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-100"
          >
            Sign out
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-6">
        <SummaryCards
          headcount={headcount.data}
          projectsByStatus={projectsByStatus.data}
          projectsByCompany={projectsByCompany.data}
          campaigns={campaigns.data}
          clients={clients.data}
        />

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <SectionCard
            title="Headcount by department"
            loading={headcount.loading}
            error={headcount.error}
            data={headcount.data}
          >
            {(data) => <HeadcountChart data={data} />}
          </SectionCard>

          <SectionCard
            title="Average salary by department"
            loading={averageSalary.loading}
            error={averageSalary.error}
            data={averageSalary.data}
            emptyMessage="No departments have any employees yet."
          >
            {(data) => <AverageSalaryChart data={data} />}
          </SectionCard>

          <SectionCard
            title="Projects by status"
            loading={projectsByStatus.loading}
            error={projectsByStatus.error}
            data={projectsByStatus.data}
            emptyMessage="No projects have been recorded yet."
          >
            {(data) => <ProjectStatusChart data={data} />}
          </SectionCard>

          <SectionCard
            title="Projects by company"
            loading={projectsByCompany.loading}
            error={projectsByCompany.error}
            data={projectsByCompany.data}
          >
            {(data) => <ProjectByCompanyChart data={data} />}
          </SectionCard>
        </div>

        <SectionCard
          title="Campaign budget vs. revenue generated"
          loading={campaigns.loading}
          error={campaigns.error}
          data={campaigns.data}
          emptyMessage="No campaigns have been recorded yet."
        >
          {(data) => (
            <div className="space-y-4">
              <CampaignBudgetVsRevenueChart data={data} />
              <CampaignTable data={data} />
            </div>
          )}
        </SectionCard>

        <SectionCard
          title="Client / project summary"
          loading={clients.loading}
          error={clients.error}
          data={clients.data}
          emptyMessage="No clients have been recorded yet."
        >
          {(data) => <ClientProjectTable data={data} />}
        </SectionCard>

        <SectionCard
          title="Latest department KPIs"
          loading={kpiLatest.loading}
          error={kpiLatest.error}
          data={kpiLatest.data}
          emptyMessage="No business KPIs have been recorded yet."
        >
          {(data) => <DepartmentKpiTable data={data} />}
        </SectionCard>

        <SectionCard
          title="KPI trend by year"
          loading={kpiByYear.loading}
          error={kpiByYear.error}
          data={kpiByYear.data}
          emptyMessage="Not enough KPI history to show a trend yet."
        >
          {(data) => <KpiTrendCharts data={data} />}
        </SectionCard>

        <SectionCard
          title="KPI year-over-year aggregates"
          loading={kpiYearlyAggregates.loading}
          error={kpiYearlyAggregates.error}
          data={kpiYearlyAggregates.data}
          emptyMessage="No business KPIs have been recorded yet."
        >
          {(data) => <KpiYearlyAggregateTable data={data} />}
        </SectionCard>
      </main>
    </div>
  )
}
