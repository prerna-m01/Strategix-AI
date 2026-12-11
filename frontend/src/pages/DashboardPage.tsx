import { AppShell, type PageSection } from '../components/layout/AppShell'
import { SectionCard } from '../components/SectionCard'
import { SummaryCards } from '../components/SummaryCards'
import { AverageSalaryChart } from '../components/charts/AverageSalaryChart'
import { CampaignBudgetVsRevenueChart } from '../components/charts/CampaignBudgetVsRevenueChart'
import { HeadcountChart } from '../components/charts/HeadcountChart'
import { KpiTrendCharts } from '../components/charts/KpiTrendCharts'
import { CampaignTable } from '../components/tables/CampaignTable'
import { ClientProjectTable } from '../components/tables/ClientProjectTable'
import { DepartmentKpiTable } from '../components/tables/DepartmentKpiTable'
import { Glossary } from '../components/ui/Glossary'
import { Notice } from '../components/ui/Notice'
import { RevenueEstimator } from '../components/RevenueEstimator'
import { RefreshButton } from '../components/ui/RefreshButton'
import { StageStrip } from '../components/ui/StageStrip'
import { useAnalyticsBundle } from '../hooks/useAnalyticsBundle'
import { countByStatus } from '../lib/campaigns'

// Module-level so the sidebar's scroll tracking is set up once.
const SECTIONS: PageSection[] = [
  { id: 'summary', label: 'Summary' },
  { id: 'campaigns', label: 'Campaigns' },
  { id: 'results', label: 'Yearly results' },
  { id: 'people', label: 'People' },
  { id: 'clients', label: 'Clients & projects' },
]

function SectionHeading({ id, title }: { id: string; title: string }) {
  return (
    <h2
      id={`${id}-heading`}
      className="text-xs font-semibold uppercase tracking-wider text-slate-500"
    >
      {title}
    </h2>
  )
}

export function DashboardPage() {
  const analytics = useAnalyticsBundle()
  const {
    headcount,
    averageSalary,
    projectsByStatus,
    campaigns,
    clients,
    kpiLatest,
    kpiByYear,
  } = analytics

  const empty =
    !analytics.loading &&
    campaigns.data?.length === 0 &&
    clients.data?.length === 0 &&
    (headcount.data ?? []).every((row) => row.employee_count === 0)

  return (
    <AppShell
      current="/"
      sections={SECTIONS}
      actions={<RefreshButton onClick={analytics.reloadAll} loading={analytics.loading} />}
    >
      <div className="space-y-10">
        {empty && (
          <Notice tone="warning" title="No business data yet">
            Load the company data to fill this dashboard.
          </Notice>
        )}

        <section id="summary" aria-labelledby="summary-heading" className="scroll-mt-6 space-y-4">
          <SectionHeading id="summary" title="Summary" />
          <SummaryCards
            headcount={headcount.data}
            projectsByStatus={projectsByStatus.data}
            campaigns={campaigns.data}
            clients={clients.data}
          />
          <Glossary
            terms={[
              'budget',
              'revenue',
              'returnPerSpent',
              'roi',
              'kpi',
              'operatingMargin',
              'clientRetention',
              'statuses',
            ]}
          />
        </section>

        <section id="campaigns" aria-labelledby="campaigns-heading" className="scroll-mt-6 space-y-4">
          <SectionHeading id="campaigns" title="Campaigns" />
          {campaigns.data && campaigns.data.length > 0 && (
            <StageStrip title="Campaigns by stage" items={countByStatus(campaigns.data)} />
          )}
          <SectionCard
            title="Which kinds of campaign earn the most?"
            description="Spent (teal) and earned (orange) per channel, best earner first. Orange longer than teal means profit. Campaigns not started yet are left out."
            loading={campaigns.loading}
            error={campaigns.error}
            data={campaigns.data}
            onRetry={campaigns.reload}
            emptyMessage="No campaigns yet."
          >
            {(data) => <CampaignBudgetVsRevenueChart data={data} />}
          </SectionCard>
          <section
            aria-labelledby="estimator-heading"
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h3 id="estimator-heading" className="text-sm font-semibold text-slate-800">
              What would a new campaign earn?
            </h3>
            <p className="mb-4 mt-0.5 text-xs text-slate-500">
              A machine-learning model trained on our finished campaigns estimates the revenue.
            </p>
            <RevenueEstimator />
          </section>
          <SectionCard
            title="Top campaigns by revenue"
            description="Net return is earned minus spent. ROI is that as a percentage of what was spent."
            loading={campaigns.loading}
            error={campaigns.error}
            data={campaigns.data}
            onRetry={campaigns.reload}
            emptyMessage="No campaigns yet."
          >
            {(data) => <CampaignTable data={data} />}
          </SectionCard>
        </section>

        <section id="results" aria-labelledby="results-heading" className="scroll-mt-6 space-y-4">
          <SectionHeading id="results" title="Yearly results" />
          <SectionCard
            title="How is each department doing?"
            description="Latest yearly results. Higher operating margin and client retention are better."
            loading={kpiLatest.loading}
            error={kpiLatest.error}
            data={kpiLatest.data}
            onRetry={kpiLatest.reload}
            emptyMessage="No yearly results yet."
          >
            {(data) => <DepartmentKpiTable data={data} />}
          </SectionCard>
          <SectionCard
            title="Are things getting better over the years?"
            description="One chart per measure. A rising line means the number grew."
            loading={kpiByYear.loading}
            error={kpiByYear.error}
            data={kpiByYear.data}
            onRetry={kpiByYear.reload}
            emptyMessage="Not enough history to show a trend yet."
          >
            {(data) => <KpiTrendCharts data={data} />}
          </SectionCard>
        </section>

        <section id="people" aria-labelledby="people-heading" className="scroll-mt-6 space-y-4">
          <SectionHeading id="people" title="People" />
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <SectionCard
              title="How many people work in each team?"
              description="Employees on record per department."
              loading={headcount.loading}
              error={headcount.error}
              data={headcount.data}
              onRetry={headcount.reload}
              emptyMessage="No departments yet."
            >
              {(data) => <HeadcountChart data={data} />}
            </SectionCard>
            <SectionCard
              title="What does each team pay on average?"
              description="Average yearly salary per department."
              loading={averageSalary.loading}
              error={averageSalary.error}
              data={averageSalary.data}
              onRetry={averageSalary.reload}
              emptyMessage="No employees yet."
            >
              {(data) => <AverageSalaryChart data={data} />}
            </SectionCard>
          </div>
        </section>

        <section id="clients" aria-labelledby="clients-heading" className="scroll-mt-6 space-y-4">
          <SectionHeading id="clients" title="Clients & projects" />
          {projectsByStatus.data && projectsByStatus.data.length > 0 && (
            <StageStrip
              title="Projects by stage"
              items={projectsByStatus.data.map((row) => ({
                status: row.status,
                count: row.project_count,
              }))}
            />
          )}
          <SectionCard
            title="Our biggest clients"
            description="Clients ranked by the total budget of the projects we run for them."
            loading={clients.loading}
            error={clients.error}
            data={clients.data}
            onRetry={clients.reload}
            emptyMessage="No clients yet."
          >
            {(data) => <ClientProjectTable data={data} />}
          </SectionCard>
        </section>
      </div>
    </AppShell>
  )
}
