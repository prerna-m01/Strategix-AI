import type {
  CampaignBudgetVsRevenue,
  ClientProjectSummary,
  HeadcountByDepartment,
  ProjectCountByCompany,
  ProjectCountByStatus,
} from '../types/analytics'
import { formatAmount, formatNumber } from '../lib/format'

interface SummaryCardsProps {
  headcount: HeadcountByDepartment[] | null
  projectsByStatus: ProjectCountByStatus[] | null
  projectsByCompany: ProjectCountByCompany[] | null
  campaigns: CampaignBudgetVsRevenue[] | null
  clients: ClientProjectSummary[] | null
}

interface Card {
  label: string
  value: number | null
  format: (value: number) => string
  caption: string
}

/**
 * Plain client-side sums/counts over data the API already returned
 * correctly (e.g. total headcount = sum of each department's
 * employee_count). No metric here is recomputed with different logic
 * than the backend — this is display aggregation only.
 *
 * `null` means the source request has not succeeded (shown as "—"),
 * which is deliberately distinct from a real value of 0.
 */
export function SummaryCards({
  headcount,
  projectsByStatus,
  projectsByCompany,
  campaigns,
  clients,
}: SummaryCardsProps) {
  const sum = <T,>(rows: T[] | null, pick: (row: T) => number) =>
    rows === null ? null : rows.reduce((total, row) => total + pick(row), 0)

  const cards: Card[] = [
    {
      label: 'Companies',
      value: projectsByCompany?.length ?? null,
      format: formatNumber,
      caption: 'Company records',
    },
    {
      label: 'Departments',
      value: headcount?.length ?? null,
      format: formatNumber,
      caption: 'Across all companies',
    },
    {
      label: 'Employees',
      value: sum(headcount, (row) => row.employee_count),
      format: formatNumber,
      caption: 'Total headcount',
    },
    {
      label: 'Clients',
      value: clients?.length ?? null,
      format: formatNumber,
      caption: 'Client records',
    },
    {
      label: 'Projects',
      value: sum(projectsByStatus, (row) => row.project_count),
      format: formatNumber,
      caption: 'All statuses',
    },
    {
      label: 'Campaigns',
      value: campaigns?.length ?? null,
      format: formatNumber,
      caption: 'All statuses',
    },
    {
      label: 'Campaign budget',
      value: sum(campaigns, (row) => row.budget),
      format: formatAmount,
      caption: 'Sum of campaign budgets',
    },
    {
      label: 'Campaign revenue',
      value: sum(campaigns, (row) => row.revenue_generated),
      format: formatAmount,
      caption: 'Revenue generated to date',
    },
  ]

  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {cards.map((card) => (
        <div
          key={card.label}
          className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
        >
          <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
            {card.label}
          </dt>
          <dd className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">
            {card.value === null ? (
              <span title="Not available" aria-label="Not available">
                —
              </span>
            ) : (
              card.format(card.value)
            )}
          </dd>
          <dd className="mt-0.5 text-xs text-slate-400">{card.caption}</dd>
        </div>
      ))}
    </dl>
  )
}
