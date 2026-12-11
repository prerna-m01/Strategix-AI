import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AXIS_TICK, GRID_COLOR, SERIES_COLORS, TOOLTIP_STYLE } from '../../lib/chartTheme'
import { formatAmount } from '../../lib/format'

export interface RankedBarDatum {
  label: string
  value: number
}

const ROW_HEIGHT = 34
const AXIS_HEIGHT = 30
const CHAR_WIDTH = 7 // approximate width of a 12px axis character

/**
 * One measure across named categories, as horizontal bars ranked
 * largest first. Names read left to right instead of slanting under the
 * axis. It is at least tall enough for every row, and stretches to fill
 * its card when the card beside it is taller.
 */
export function RankedBarChart({
  data,
  valueName,
  formatValue = formatAmount,
  formatTick = formatAmount,
  allowDecimals = true,
  keepOrder = false,
}: {
  data: RankedBarDatum[]
  valueName: string
  formatValue?: (value: number) => string
  formatTick?: (value: number) => string
  allowDecimals?: boolean
  // Keep the given order (e.g. planned -> completed) instead of ranking.
  keepOrder?: boolean
}) {
  const ranked = keepOrder ? data : [...data].sort((a, b) => b.value - a.value)
  const longestLabel = Math.max(...ranked.map((row) => row.label.length), 4)
  const labelWidth = Math.min(Math.max(longestLabel * CHAR_WIDTH, 60), 190)

  return (
    <ResponsiveContainer
      width="100%"
      height="100%"
      minHeight={ranked.length * ROW_HEIGHT + AXIS_HEIGHT}
    >
      <BarChart data={ranked} layout="vertical" margin={{ left: 4, right: 16 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} horizontal={false} />
        <XAxis
          type="number"
          tick={AXIS_TICK}
          allowDecimals={allowDecimals}
          tickFormatter={(value: number) => formatTick(value)}
        />
        <YAxis
          type="category"
          dataKey="label"
          tick={AXIS_TICK}
          width={labelWidth}
          interval={0}
        />
        <Tooltip
          contentStyle={TOOLTIP_STYLE}
          cursor={{ fill: '#f1f5f9' }}
          formatter={(value) => [formatValue(Number(value)), valueName]}
        />
        <Bar
          dataKey="value"
          name={valueName}
          fill={SERIES_COLORS[0]}
          radius={[0, 4, 4, 0]}
          barSize={18}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
