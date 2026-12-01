import { describe, expect, it } from 'vitest'
import type { CampaignBudgetVsRevenue } from '../types/analytics'
import { summarizeByCampaignType } from './campaigns'

function campaign(
  overrides: Partial<CampaignBudgetVsRevenue>,
): CampaignBudgetVsRevenue {
  return {
    campaign_id: 1,
    campaign_code: 'C1',
    campaign_name: 'Campaign',
    campaign_type: 'Email',
    status: 'completed',
    project_id: 1,
    project_name: 'Project',
    budget: 100,
    revenue_generated: 150,
    net_return: 50,
    roi_percent: 50,
    ...overrides,
  }
}

describe('summarizeByCampaignType', () => {
  it('totals each type, ranks by revenue and computes ROI from the totals', () => {
    const totals = summarizeByCampaignType([
      campaign({ campaign_type: 'Email', budget: 100, revenue_generated: 150 }),
      campaign({ campaign_type: 'Email', budget: 100, revenue_generated: 250 }),
      campaign({ campaign_type: 'Search', budget: 1000, revenue_generated: 900 }),
    ])

    expect(totals.map((row) => row.campaign_type)).toEqual(['Search', 'Email'])
    expect(totals[1]).toMatchObject({
      campaigns: 2,
      budget: 200,
      revenue_generated: 400,
      roi_percent: 100,
    })
    expect(totals[0].roi_percent).toBe(-10)
  })

  it('leaves out planned campaigns, which have no revenue yet', () => {
    const totals = summarizeByCampaignType([
      campaign({ status: 'planned', budget: 5000, revenue_generated: 0 }),
      campaign({ status: 'active', budget: 100, revenue_generated: 80 }),
    ])

    expect(totals).toHaveLength(1)
    expect(totals[0]).toMatchObject({ campaigns: 1, budget: 100 })
  })

  it('reports ROI as null when a type has no budget', () => {
    const [row] = summarizeByCampaignType([
      campaign({ budget: 0, revenue_generated: 10 }),
    ])

    expect(row.roi_percent).toBeNull()
  })
})
