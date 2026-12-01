import { AppShell } from '../components/layout/AppShell'
import { SectionCard } from '../components/SectionCard'
import { AverageSalaryChart } from '../components/charts/AverageSalaryChart'
import { CampaignBudgetVsRevenueChart } from '../components/charts/CampaignBudgetVsRevenueChart'
import { HeadcountChart } from '../components/charts/HeadcountChart'
import { KpiTrendCharts } from '../components/charts/KpiTrendCharts'
import { ProjectByCompanyChart } from '../components/charts/ProjectByCompanyChart'
import { ProjectStatusChart } from '../components/charts/ProjectStatusChart'
import { CampaignTable } from '../components/tables/CampaignTable'
import { ClientProjectTable } from '../components/tables/ClientProjectTable'
import { DepartmentKpiTable } from '../components/tables/DepartmentKpiTable'
import { KpiYearlyAggregateTable } from '../components/tables/KpiYearlyAggregateTable'
import { Notice } from '../components/ui/Notice'
import { PageActions } from '../components/ui/PageActions'
import { useAnalyticsBundle } from '../hooks/useAnalyticsBundle'

export function AnalyticsPage() {
  const analytics = useAnalyticsBundle()
  const {
    headcount,
    averageSalary,
    projectsByStatus,
    projectsByCompany,
    campaigns,
    clients,
    kpiLatest,
    kpiByYear,
    kpiYearlyAggregates,
  } = analytics

  return (
    <AppShell
      current="/analytics"
      actions={
        <PageActions
          loading={analytics.loading}
          lastUpdated={analytics.lastUpdated}
          onRefresh={analytics.reloadAll}
        />
      }
    >
      <div className="space-y-6">
        <Notice tone="neutral">
          Budgets, revenue and salaries are stored without a currency, so they are shown
          as plain numbers. KPI values are shown in the unit recorded with them.
          Companies that share a name are labelled with their record id (e.g. #2).
        </Notice>

        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Workforce</h2>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <SectionCard
            title="Headcount by department"
            loading={headcount.loading}
            error={headcount.error}
            data={headcount.data}
            onRetry={headcount.reload}
            emptyMessage="No departments have been recorded yet."
          >
            {(data) => <HeadcountChart data={data} />}
          </SectionCard>

          <SectionCard
            title="Average salary by department"
            description="Only departments with at least one employee."
            loading={averageSalary.loading}
            error={averageSalary.error}
            data={averageSalary.data}
            onRetry={averageSalary.reload}
            emptyMessage="No departments have any employees yet."
          >
            {(data) => <AverageSalaryChart data={data} />}
          </SectionCard>
        </div>

        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Projects &amp; clients</h2>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <SectionCard
            title="Projects by status"
            loading={projectsByStatus.loading}
            error={projectsByStatus.error}
            data={projectsByStatus.data}
            onRetry={projectsByStatus.reload}
            emptyMessage="No projects have been recorded yet."
          >
            {(data) => <ProjectStatusChart data={data} />}
          </SectionCard>

          <SectionCard
            title="Projects by company"
            description="Includes companies with no projects (0)."
            loading={projectsByCompany.loading}
            error={projectsByCompany.error}
            data={projectsByCompany.data}
            onRetry={projectsByCompany.reload}
            emptyMessage="No companies have been recorded yet."
          >
            {(data) => <ProjectByCompanyChart data={data} />}
          </SectionCard>
        </div>

        <SectionCard
          title="Client / project summary"
          loading={clients.loading}
          error={clients.error}
          data={clients.data}
          onRetry={clients.reload}
          emptyMessage="No clients have been recorded yet."
        >
          {(data) => <ClientProjectTable data={data} />}
        </SectionCard>

        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Campaigns</h2>
        <SectionCard
          title="Campaign budget vs. revenue generated"
          description="Chart: totals per campaign type, planned campaigns excluded. Table: individual campaigns. ROI = (revenue − budget) ÷ budget, N/A when the budget is zero."
          loading={campaigns.loading}
          error={campaigns.error}
          data={campaigns.data}
          onRetry={campaigns.reload}
          emptyMessage="No campaigns have been recorded yet."
        >
          {(data) => (
            <div className="space-y-4">
              <CampaignBudgetVsRevenueChart data={data} />
              <CampaignTable data={data} />
            </div>
          )}
        </SectionCard>

        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Business KPIs</h2>
        <SectionCard
          title="Latest department KPIs"
          loading={kpiLatest.loading}
          error={kpiLatest.error}
          data={kpiLatest.data}
          onRetry={kpiLatest.reload}
          emptyMessage="No business KPIs have been recorded yet."
        >
          {(data) => <DepartmentKpiTable data={data} />}
        </SectionCard>

        <SectionCard
          title="KPI trend by year"
          description="One chart per metric, since metrics use different units."
          loading={kpiByYear.loading}
          error={kpiByYear.error}
          data={kpiByYear.data}
          onRetry={kpiByYear.reload}
          emptyMessage="Not enough KPI history to show a trend yet."
        >
          {(data) => <KpiTrendCharts data={data} />}
        </SectionCard>

        <SectionCard
          title="KPI year-over-year aggregates"
          loading={kpiYearlyAggregates.loading}
          error={kpiYearlyAggregates.error}
          data={kpiYearlyAggregates.data}
          onRetry={kpiYearlyAggregates.reload}
          emptyMessage="No business KPIs have been recorded yet."
        >
          {(data) => <KpiYearlyAggregateTable data={data} />}
        </SectionCard>
      </div>
    </AppShell>
  )
}
