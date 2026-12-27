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
import { summarizeByCampaignType, type TypeTotal } from '../../lib/campaigns'
import { formatCurrency, formatMoneyCompact, formatRoi } from '../../lib/format'
import { ByCurrency } from './ByCurrency'

const ROW_HEIGHT = 44
const AXIS_AND_LEGEND_HEIGHT = 60

function TypeTooltip({
  active,
  payload,
  currency,
}: {
  active?: boolean
  payload?: { payload: TypeTotal }[]
  currency: string
}) {
  const row = payload?.[0]?.payload
  if (!active || !row) return null

  return (
    <div style={TOOLTIP_STYLE} className="bg-white px-3 py-2 shadow-sm">
      <p className="mb-1 font-medium text-slate-800">{row.campaign_type}</p>
      <p className="text-slate-500">{row.campaigns} campaign(s)</p>
      <p className="text-slate-700">Budget: {formatCurrency(row.budget, currency)}</p>
      <p className="text-slate-700">Revenue: {formatCurrency(row.revenue_generated, currency)}</p>
      <p className="text-slate-700">ROI: {formatRoi(row.roi_percent)}</p>
    </div>
  )
}

export function CampaignBudgetVsRevenueChart({
  data,
}: {
  data: CampaignBudgetVsRevenue[]
}) {
  return (
    <ByCurrency data={data}>
      {(rows, currency) => <TypeChart data={rows} currency={currency} />}
    </ByCurrency>
  )
}

function TypeChart({ data, currency }: { data: CampaignBudgetVsRevenue[]; currency: string }) {
  const totals = summarizeByCampaignType(data)

  if (totals.length === 0) {
    return (
      <p className="py-8 text-center text-sm text-slate-500">
        No running or completed campaigns yet.
      </p>
    )
  }

  const longestLabel = Math.max(...totals.map((row) => row.campaign_type.length))

  return (
    <ResponsiveContainer
      width="100%"
      height="100%"
      minHeight={totals.length * ROW_HEIGHT + AXIS_AND_LEGEND_HEIGHT}
    >
      <BarChart data={totals} layout="vertical" barGap={2} margin={{ left: 4, right: 16 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} horizontal={false} />
        <XAxis
          type="number"
          tick={AXIS_TICK}
          tickFormatter={(value: number) => formatMoneyCompact(value, currency)}
        />
        <YAxis
          type="category"
          dataKey="campaign_type"
          tick={AXIS_TICK}
          width={Math.min(Math.max(longestLabel * 7, 60), 160)}
          interval={0}
        />
        <Tooltip content={<TypeTooltip currency={currency} />} cursor={{ fill: '#f1f5f9' }} />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        <Bar
          dataKey="budget"
          name="Budget"
          fill={SERIES_COLORS[0]}
          radius={[0, 4, 4, 0]}
          barSize={14}
        />
        <Bar
          dataKey="revenue_generated"
          name="Revenue generated"
          fill={SERIES_COLORS[1]}
          radius={[0, 4, 4, 0]}
          barSize={14}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
