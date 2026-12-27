import type {
  CampaignBudgetVsRevenue,
  ClientProjectSummary,
  HeadcountByDepartment,
  ProjectCountByStatus,
} from '../types/analytics'
import { groupByCurrency, returnPerSpent } from '../lib/campaigns'
import { formatCurrency, formatMoneyCompact, formatNumber, formatRate } from '../lib/format'

interface SummaryCardsProps {
  headcount: HeadcountByDepartment[] | null
  projectsByStatus: ProjectCountByStatus[] | null
  campaigns: CampaignBudgetVsRevenue[] | null
  clients: ClientProjectSummary[] | null
}

interface Card {
  label: string
  value: string | null
  // Full value for the tooltip when the card shows a shortened one.
  exact?: string
  caption: string
  verdict?: { text: string; good: boolean }
}

/**
 * Headline numbers in plain words. All values are simple counts or sums
 * over data the API already returned; nothing is recomputed with
 * different logic than the backend. `null` (request not finished or
 * failed) shows as "—", which is deliberately distinct from 0.
 */
export function SummaryCards({
  headcount,
  projectsByStatus,
  campaigns,
  clients,
}: SummaryCardsProps) {
  const sum = <T,>(rows: T[] | null, pick: (row: T) => number) =>
    rows === null ? null : rows.reduce((total, row) => total + pick(row), 0)
  const count = (value: number | null) => (value === null ? null : formatNumber(value))

  // One total per currency, joined with "+": $1.2M + €300K. Without any
  // campaign there is no currency to show, so the total is a plain 0.
  const groups = campaigns && groupByCurrency(campaigns)
  const money = (
    field: 'budget' | 'revenue_generated',
    format: (value: number, currency: string) => string,
  ) =>
    groups &&
    (groups.map(([currency, rows]) => format(sum(rows, (row) => row[field]) ?? 0, currency)).join(' + ') ||
      '0')

  const returns = (groups ?? []).flatMap(([currency, rows]) => {
    const ratio = returnPerSpent(rows)
    return ratio === null ? [] : [{ currency, ratio }]
  })
  const single = returns.length === 1 ? returns[0] : null
  const unit = single ? formatCurrency(1, single.currency) : '1'
  const returnText = returns.map((row) => formatRate(row.ratio, row.currency)).join(' · ')

  const cards: Card[] = [
    {
      label: 'People',
      value: count(sum(headcount, (row) => row.employee_count)),
      caption: 'Employees on record',
    },
    {
      label: 'Teams',
      value: count(headcount?.length ?? null),
      caption: 'Departments in the company',
    },
    {
      label: 'Clients',
      value: count(clients?.length ?? null),
      caption: 'Companies we do work for',
    },
    {
      label: 'Projects',
      value: count(sum(projectsByStatus, (row) => row.project_count)),
      caption: 'Pieces of client work, any stage',
    },
    {
      label: 'Campaigns',
      value: count(campaigns?.length ?? null),
      caption: 'Marketing campaigns, any stage',
    },
    {
      label: 'Spent on campaigns',
      value: money('budget', formatMoneyCompact),
      exact: money('budget', formatCurrency) ?? undefined,
      caption: 'Total of all campaign budgets',
    },
    {
      label: 'Earned from campaigns',
      value: money('revenue_generated', formatMoneyCompact),
      exact: money('revenue_generated', formatCurrency) ?? undefined,
      caption: 'Revenue brought in so far',
    },
    {
      label: `Return per ${unit} spent`,
      value: returnText || null,
      caption: returnText
        ? `Finished campaigns earned ${returnText} for every ${unit} spent`
        : 'Needs finished campaigns',
      verdict:
        single === null
          ? undefined
          : single.ratio >= 1
            ? { text: 'Making money', good: true }
            : { text: 'Losing money', good: false },
    },
  ]

  return (
    <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {cards.map((card) => (
        <div
          key={card.label}
          className="flex flex-col rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
        >
          <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
            {card.label}
          </dt>
          <dd
            className="mt-1 flex items-baseline gap-2 text-2xl font-semibold tabular-nums text-slate-900"
            title={card.exact}
          >
            {card.value === null ? (
              <span title="Not available" aria-label="Not available">
                —
              </span>
            ) : (
              card.value
            )}
            {card.verdict && (
              <span
                className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                  card.verdict.good
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'bg-amber-50 text-amber-800'
                }`}
              >
                {card.verdict.good ? '▲ ' : '▼ '}
                {card.verdict.text}
              </span>
            )}
          </dd>
          <dd className="mt-auto pt-0.5 text-xs text-slate-500">{card.caption}</dd>
        </div>
      ))}
    </dl>
  )
}
