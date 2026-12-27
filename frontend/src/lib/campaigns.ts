import type { CampaignBudgetVsRevenue } from '../types/analytics'

/**
 * Rows per currency, the currency with the most rows first. Amounts in
 * different currencies are never added together.
 */
export function groupByCurrency<T extends { currency: string }>(rows: T[]): [string, T[]][] {
  const groups = new Map<string, T[]>()
  for (const row of rows) {
    groups.set(row.currency, [...(groups.get(row.currency) ?? []), row])
  }
  return [...groups.entries()].sort(
    ([a, rowsA], [b, rowsB]) => rowsB.length - rowsA.length || a.localeCompare(b),
  )
}

export interface TypeTotal {
  campaign_type: string
  campaigns: number
  budget: number
  revenue_generated: number
  roi_percent: number | null
}

/**
 * Totals per campaign type, ranked by revenue. Planned campaigns are
 * left out: they have no realized revenue yet, so counting their budget
 * would understate every type's return. `data` must share one currency.
 */
export function summarizeByCampaignType(data: CampaignBudgetVsRevenue[]): TypeTotal[] {
  const totals = new Map<string, TypeTotal>()

  for (const row of data) {
    if (row.status === 'planned') continue
    const key = row.campaign_type || 'Unspecified'
    const total = totals.get(key) ?? {
      campaign_type: key,
      campaigns: 0,
      budget: 0,
      revenue_generated: 0,
      roi_percent: null,
    }
    total.campaigns += 1
    total.budget += row.budget
    total.revenue_generated += row.revenue_generated
    totals.set(key, total)
  }

  return [...totals.values()]
    .map((total) => ({
      ...total,
      roi_percent:
        total.budget > 0
          ? Math.round(((total.revenue_generated - total.budget) / total.budget) * 10000) / 100
          : null,
    }))
    .sort((a, b) => b.revenue_generated - a.revenue_generated)
}

/**
 * Revenue earned per 1 of budget, over completed campaigns only:
 * planned and running campaigns have not earned their full revenue yet,
 * so including them would understate the return. Null when no completed
 * campaign has a budget. `data` must share one currency.
 */
export function returnPerSpent(data: CampaignBudgetVsRevenue[]): number | null {
  const completed = data.filter((row) => row.status === 'completed')
  const budget = completed.reduce((total, row) => total + row.budget, 0)
  if (budget <= 0) return null
  const revenue = completed.reduce((total, row) => total + row.revenue_generated, 0)
  return revenue / budget
}

const STATUS_ORDER = ['planned', 'active', 'paused', 'on_hold', 'completed']

/** Position of a status in the lifecycle; unknown statuses sort last. */
export function statusRank(status: string): number {
  const index = STATUS_ORDER.indexOf(status)
  return index === -1 ? STATUS_ORDER.length : index
}

/** Campaign counts per status, in lifecycle order (planned -> completed). */
export function countByStatus(data: CampaignBudgetVsRevenue[]): { status: string; count: number }[] {
  const counts = new Map<string, number>()
  for (const row of data) {
    counts.set(row.status, (counts.get(row.status) ?? 0) + 1)
  }
  return [...counts.entries()]
    .map(([status, count]) => ({ status, count }))
    .sort((a, b) => statusRank(a.status) - statusRank(b.status) || a.status.localeCompare(b.status))
}
