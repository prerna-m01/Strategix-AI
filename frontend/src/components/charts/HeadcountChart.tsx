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
import type { HeadcountByDepartment } from '../../types/analytics'
import { disambiguateLabel } from '../../lib/format'

export function HeadcountChart({
  data,
}: {
  data: HeadcountByDepartment[]
}) {
  const allNames = data.map((row) => row.department_name)

  const chartData = data.map((row) => ({
    label: disambiguateLabel(
      row.department_name,
      row.department_id,
      allNames,
    ),
    employee_count: row.employee_count,
  }))

  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={chartData}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} vertical={false} />
        <XAxis
          dataKey="label"
          tick={AXIS_TICK}
          interval={0}
          angle={-20}
          textAnchor="end"
          height={60}
        />
        <YAxis allowDecimals={false} tick={AXIS_TICK} />
        <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: '#f1f5f9' }} />
        <Bar
          dataKey="employee_count"
          name="Employees"
          fill={SERIES_COLORS[0]}
          radius={[4, 4, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
