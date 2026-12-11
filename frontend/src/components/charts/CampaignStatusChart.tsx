import type { CampaignBudgetVsRevenue } from '../../types/analytics'
import { countByStatus } from '../../lib/campaigns'
import { stageLabel } from '../../lib/format'
import { RankedBarChart } from './RankedBarChart'

/** Campaigns per stage, in lifecycle order: planned -> completed. */
export function CampaignStatusChart({
  data,
}: {
  data: CampaignBudgetVsRevenue[]
}) {
  return (
    <RankedBarChart
      valueName="Campaigns"
      allowDecimals={false}
      keepOrder
      data={countByStatus(data).map((row) => ({
        label: stageLabel(row.status),
        value: row.count,
      }))}
    />
  )
}
