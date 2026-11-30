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
import type { AverageSalaryByDepartment } from '../../types/analytics'
import { formatAmount, formatCompact } from '../../lib/format'

export function AverageSalaryChart({
  data,
}: {
  data: AverageSalaryByDepartment[]
}) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} vertical={false} />
        <XAxis
          dataKey="department_name"
          tick={AXIS_TICK}
          interval={0}
          angle={-20}
          textAnchor="end"
          height={60}
        />
        <YAxis
          tick={AXIS_TICK}
          tickFormatter={(value: number) => formatCompact(value)}
        />
        <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: '#f1f5f9' }} formatter={(value) => formatAmount(Number(value))} />
        <Bar
          dataKey="average_salary"
          name="Average salary"
          fill={SERIES_COLORS[0]}
          radius={[4, 4, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
