import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AXIS_TICK, GRID_COLOR, SERIES_COLORS, TOOLTIP_STYLE } from '../../lib/chartTheme'
import type { CampaignBudgetVsRevenue } from '../../types/analytics'
import { formatAmount, formatCompact } from '../../lib/format'

export function CampaignBudgetVsRevenueChart({
  data,
}: {
  data: CampaignBudgetVsRevenue[]
}) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data} barGap={2}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} vertical={false} />
        <XAxis
          dataKey="campaign_name"
          tick={AXIS_TICK}
          interval={0}
          angle={-20}
          textAnchor="end"
          height={70}
        />
        <YAxis
          tick={AXIS_TICK}
          tickFormatter={(value: number) => formatCompact(value)}
        />
        <Tooltip
          contentStyle={TOOLTIP_STYLE}
          cursor={{ fill: '#f1f5f9' }}
          formatter={(value) => formatAmount(Number(value))}
        />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        <Bar dataKey="budget" name="Budget" fill={SERIES_COLORS[0]} radius={[4, 4, 0, 0]} />
        <Bar
          dataKey="revenue_generated"
          name="Revenue generated"
          fill={SERIES_COLORS[1]}
          radius={[4, 4, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
