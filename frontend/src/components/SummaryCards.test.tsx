import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { CampaignBudgetVsRevenue } from '../types/analytics'
import { SummaryCards } from './SummaryCards'

const campaign = (currency: string, budget: number, revenue: number): CampaignBudgetVsRevenue => ({
  campaign_id: budget,
  campaign_code: 'C',
  campaign_name: 'Campaign',
  campaign_type: 'Email',
  status: 'completed',
  project_id: 1,
  project_name: 'Project',
  budget,
  revenue_generated: revenue,
  net_return: revenue - budget,
  roi_percent: 0,
  currency,
})

const show = (campaigns: CampaignBudgetVsRevenue[]) =>
  render(<SummaryCards headcount={[]} projectsByStatus={[]} campaigns={campaigns} clients={[]} />)

describe('SummaryCards currencies', () => {
  it('shows one currency with its symbol', () => {
    show([campaign('EUR', 1000, 1500)])
    expect(screen.getByText('€1K')).toBeInTheDocument()
    expect(screen.getByText('Return per €1 spent')).toBeInTheDocument()
    expect(screen.getByText('€1.50')).toBeInTheDocument()
  })

  it('never adds up different currencies', () => {
    show([campaign('USD', 1000, 1500), campaign('EUR', 2000, 1000)])
    expect(screen.getByText('€2K + $1K')).toBeInTheDocument()
    expect(screen.getByText('€0.50 · $1.50')).toBeInTheDocument()
    expect(screen.queryByText(/3K/)).not.toBeInTheDocument()
  })
})
