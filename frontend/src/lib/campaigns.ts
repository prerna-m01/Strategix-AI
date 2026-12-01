import type { CampaignBudgetVsRevenue } from '../types/analytics'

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
 * would understate every type's return.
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
