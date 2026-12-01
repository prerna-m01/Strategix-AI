import { AppShell } from '../components/layout/AppShell'
import { SectionCard } from '../components/SectionCard'
import { SummaryCards } from '../components/SummaryCards'
import { CampaignBudgetVsRevenueChart } from '../components/charts/CampaignBudgetVsRevenueChart'
import { HeadcountChart } from '../components/charts/HeadcountChart'
import { ProjectStatusChart } from '../components/charts/ProjectStatusChart'
import { DepartmentKpiTable } from '../components/tables/DepartmentKpiTable'
import { Notice } from '../components/ui/Notice'
import { PageActions } from '../components/ui/PageActions'
import { useAnalyticsBundle } from '../hooks/useAnalyticsBundle'

const AI_LINKS = [
  {
    href: '#/knowledge',
    title: 'Knowledge Assistant',
    text: 'Ask about the project documentation; answers quote their sources.',
  },
  {
    href: '#/decision',
    title: 'Decision Assistant',
    text: 'Combine analytics, model status and documentation for one question.',
  },
  {
    href: '#/prediction',
    title: 'Revenue Prediction',
    text: 'See whether enough campaign data exists to train a revenue model.',
  },
]

export function OverviewPage() {
  const analytics = useAnalyticsBundle()
  const { headcount, campaigns, clients, projectsByStatus, kpiLatest } = analytics

  const sparse =
    !analytics.loading &&
    campaigns.data?.length === 0 &&
    clients.data?.length === 0 &&
    (headcount.data ?? []).every((row) => row.employee_count === 0)

  return (
    <AppShell
      current="/"
      actions={
        <PageActions
          loading={analytics.loading}
          lastUpdated={analytics.lastUpdated}
          onRefresh={analytics.reloadAll}
        />
      }
    >
      <div className="space-y-6">
        {sparse && (
          <Notice tone="warning" title="Little business data is loaded">
            The database currently has no employees, clients or campaigns, so most
            figures below are zero or empty. That reflects the database, not an error.
            See <a className="font-medium underline" href="#/system">System &amp; Data Status</a>{' '}
            for what is loaded and what is blocking the data load.
          </Notice>
        )}

        <SummaryCards
          headcount={headcount.data}
          projectsByStatus={projectsByStatus.data}
          projectsByCompany={analytics.projectsByCompany.data}
          campaigns={campaigns.data}
          clients={clients.data}
        />

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <SectionCard
            title="Campaign budget vs. revenue by type"
            description="Totals per campaign type, highest revenue first. Planned campaigns are excluded (no revenue yet). Hover for ROI."
            loading={campaigns.loading}
            error={campaigns.error}
            data={campaigns.data}
            onRetry={campaigns.reload}
            emptyMessage="No campaigns have been recorded yet."
          >
            {(data) => <CampaignBudgetVsRevenueChart data={data} />}
          </SectionCard>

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
            title="Latest department KPIs"
            description="Most recent year recorded for each department and metric."
            loading={kpiLatest.loading}
            error={kpiLatest.error}
            data={kpiLatest.data}
            onRetry={kpiLatest.reload}
            emptyMessage="No business KPIs have been recorded yet."
          >
            {(data) => <DepartmentKpiTable data={data} />}
          </SectionCard>
        </div>

        <section aria-labelledby="ai-features">
          <h2 id="ai-features" className="mb-3 text-sm font-semibold text-slate-800">
            AI features
          </h2>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {AI_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                className="group rounded-xl border border-slate-200 bg-white p-4 shadow-sm hover:border-blue-300 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
              >
                <p className="text-sm font-semibold text-slate-900 group-hover:text-blue-700">
                  {link.title} <span aria-hidden="true">→</span>
                </p>
                <p className="mt-1 text-sm text-slate-500">{link.text}</p>
              </a>
            ))}
          </div>
        </section>
      </div>
    </AppShell>
  )
}
