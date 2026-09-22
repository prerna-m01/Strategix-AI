import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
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
        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
        <XAxis
          dataKey="label"
          tick={{ fontSize: 12 }}
          interval={0}
          angle={-20}
          textAnchor="end"
          height={60}
        />
        <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
        <Tooltip />
        <Bar
          dataKey="employee_count"
          name="Employees"
          fill="#3b82f6"
          radius={[4, 4, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
