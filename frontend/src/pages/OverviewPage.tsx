import { AppShell } from '../components/layout/AppShell'
import { ExportReportButton } from '../components/ExportReportButton'
import { AlertsPanel } from '../components/AlertsPanel'
import { SectionCard } from '../components/SectionCard'
import { SummaryCards } from '../components/SummaryCards'
import { CampaignBudgetVsRevenueChart } from '../components/charts/CampaignBudgetVsRevenueChart'
import { CampaignStatusChart } from '../components/charts/CampaignStatusChart'
import { HeadcountChart } from '../components/charts/HeadcountChart'
import { ProjectStatusChart } from '../components/charts/ProjectStatusChart'
import { DepartmentKpiTable } from '../components/tables/DepartmentKpiTable'
import { Glossary } from '../components/ui/Glossary'
import { Notice } from '../components/ui/Notice'
import { PageActions } from '../components/ui/PageActions'
import { getAlerts } from '../api/analytics'
import { useAnalyticsBundle } from '../hooks/useAnalyticsBundle'
import { useApiData } from '../hooks/useAnalyticsData'

const AI_LINKS = [
  {
    href: '#/knowledge',
    title: 'Ask a question',
    text: 'Type a question in plain words; the answer shows where it came from.',
  },
  {
    href: '#/decision',
    title: 'Get a recommendation',
    text: 'Combines the numbers, the forecast and the documents into suggested next steps.',
  },
  {
    href: '#/prediction',
    title: 'Revenue forecast',
    text: 'See whether campaign earnings can be predicted, and how accurately.',
  },
]

export function OverviewPage() {
  const analytics = useAnalyticsBundle()
  const alerts = useApiData(getAlerts)
  const { headcount, campaigns, clients, projectsByStatus, kpiLatest } = analytics

  const sparse =
    !analytics.loading &&
    campaigns.data?.length === 0 &&
    clients.data?.length === 0 &&
    (headcount.data ?? []).every((row) => row.employee_count === 0)

  return (
    <AppShell
      current="/overview"
      actions={
        <>
          <ExportReportButton />
          <PageActions
            loading={analytics.loading}
            lastUpdated={analytics.lastUpdated}
            onRefresh={() => {
              analytics.reloadAll()
              alerts.reload()
            }}
          />
        </>
      }
    >
      <div className="space-y-6">
        {sparse && (
          <Notice tone="warning" title="Little business data is loaded">
            The database currently has no employees, clients or campaigns, so most
            figures below are zero or empty. That reflects the database, not an error.
            See <a className="font-medium underline" href="#/system">System health</a>{' '}
            for what is loaded.
          </Notice>
        )}

        <Glossary terms={['budget', 'revenue', 'returnPerSpent', 'kpi', 'statuses']} />

        <SummaryCards
          headcount={headcount.data}
          projectsByStatus={projectsByStatus.data}
          campaigns={campaigns.data}
          clients={clients.data}
        />

        <SectionCard
          title="What needs attention?"
          description="Risks and opportunities found by fixed rules in the current records. Select one to see the record behind it."
          loading={alerts.loading}
          error={alerts.error}
          data={alerts.data}
          onRetry={alerts.reload}
          emptyMessage="Nothing needs attention right now."
        >
          {(data) => <AlertsPanel alerts={data} />}
        </SectionCard>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <SectionCard
            title="Which kinds of campaign earn the most?"
            description="Money spent (blue) and money earned (orange) for each type of campaign, best earner at the top. Orange longer than blue means that type made a profit. Unstarted campaigns are left out. Hover a row for details."
            loading={campaigns.loading}
            error={campaigns.error}
            data={campaigns.data}
            onRetry={campaigns.reload}
            emptyMessage="No campaigns have been recorded yet."
          >
            {(data) => <CampaignBudgetVsRevenueChart data={data} />}
          </SectionCard>

          <SectionCard
            title="How many people work in each team?"
            description="Employees on record per department, largest team first."
            loading={headcount.loading}
            error={headcount.error}
            data={headcount.data}
            onRetry={headcount.reload}
            emptyMessage="No departments have been recorded yet."
          >
            {(data) => <HeadcountChart data={data} />}
          </SectionCard>

          <SectionCard
            title="Where are our projects up to?"
            description="Client projects by stage, from not started to finished."
            loading={projectsByStatus.loading}
            error={projectsByStatus.error}
            data={projectsByStatus.data}
            onRetry={projectsByStatus.reload}
            emptyMessage="No projects have been recorded yet."
          >
            {(data) => <ProjectStatusChart data={data} />}
          </SectionCard>

          <SectionCard
            title="Where are our campaigns up to?"
            description="Marketing campaigns by stage. Only finished campaigns have their final results."
            loading={campaigns.loading}
            error={campaigns.error}
            data={campaigns.data}
            onRetry={campaigns.reload}
            emptyMessage="No campaigns have been recorded yet."
          >
            {(data) => <CampaignStatusChart data={data} />}
          </SectionCard>
        </div>

        <SectionCard
          title="How is each department doing?"
          description="The latest yearly results for each department. Higher operating margin and client retention are better."
          loading={kpiLatest.loading}
          error={kpiLatest.error}
          data={kpiLatest.data}
          onRetry={kpiLatest.reload}
          emptyMessage="No yearly results have been recorded yet."
        >
          {(data) => <DepartmentKpiTable data={data} />}
        </SectionCard>

        <section aria-labelledby="ai-features">
          <h2 id="ai-features" className="mb-3 text-sm font-semibold text-slate-800">
            Want to dig deeper?
          </h2>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {AI_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                className="group rounded-xl border border-slate-200 bg-white p-4 shadow-sm hover:border-brand-300 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
              >
                <p className="text-sm font-semibold text-slate-900 group-hover:text-brand-700">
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
