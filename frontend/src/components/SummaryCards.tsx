import type {
  CampaignBudgetVsRevenue,
  ClientProjectSummary,
  HeadcountByDepartment,
  ProjectCountByCompany,
  ProjectCountByStatus,
} from '../types/analytics'
import { formatCurrency, formatNumber } from '../lib/format'

interface SummaryCardsProps {
  headcount: HeadcountByDepartment[] | null
  projectsByStatus: ProjectCountByStatus[] | null
  projectsByCompany: ProjectCountByCompany[] | null
  campaigns: CampaignBudgetVsRevenue[] | null
  clients: ClientProjectSummary[] | null
}

/**
 * Plain client-side sums/counts over data the API already returned
 * correctly (e.g. total headcount = sum of each department's
 * employee_count). No metric here is recomputed with different logic
 * than the backend — this is display aggregation only.
 */
export function SummaryCards({
  headcount,
  projectsByStatus,
  projectsByCompany,
  campaigns,
  clients,
}: SummaryCardsProps) {
  const totalEmployees =
    headcount?.reduce((sum, row) => sum + row.employee_count, 0) ?? null

  const totalDepartments = headcount?.length ?? null

  const totalCompanies = projectsByCompany?.length ?? null

  const totalProjects =
    projectsByStatus?.reduce((sum, row) => sum + row.project_count, 0) ??
    null

  const totalClients = clients?.length ?? null

  const totalCampaigns = campaigns?.length ?? null

  const totalBudget =
    campaigns?.reduce((sum, row) => sum + row.budget, 0) ?? null

  const totalRevenue =
    campaigns?.reduce((sum, row) => sum + row.revenue_generated, 0) ??
    null

  const cards: { label: string; value: string }[] = [
    {
      label: 'Companies',
      value: totalCompanies === null ? '—' : formatNumber(totalCompanies),
    },
    {
      label: 'Departments',
      value:
        totalDepartments === null ? '—' : formatNumber(totalDepartments),
    },
    {
      label: 'Employees',
      value: totalEmployees === null ? '—' : formatNumber(totalEmployees),
    },
    {
      label: 'Clients',
      value: totalClients === null ? '—' : formatNumber(totalClients),
    },
    {
      label: 'Projects',
      value: totalProjects === null ? '—' : formatNumber(totalProjects),
    },
    {
      label: 'Campaigns',
      value: totalCampaigns === null ? '—' : formatNumber(totalCampaigns),
    },
    {
      label: 'Campaign budget',
      value: totalBudget === null ? '—' : formatCurrency(totalBudget),
    },
    {
      label: 'Campaign revenue',
      value: totalRevenue === null ? '—' : formatCurrency(totalRevenue),
    },
  ]

  return (
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
      {cards.map((card) => (
        <div
          key={card.label}
          className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
        >
          <p className="text-xs font-medium text-slate-500">
            {card.label}
          </p>
          <p className="mt-1 text-xl font-semibold text-slate-800">
            {card.value}
          </p>
        </div>
      ))}
    </div>
  )
}
