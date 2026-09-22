import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { AverageSalaryByDepartment } from '../../types/analytics'
import { formatCurrency } from '../../lib/format'

export function AverageSalaryChart({
  data,
}: {
  data: AverageSalaryByDepartment[]
}) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
        <XAxis
          dataKey="department_name"
          tick={{ fontSize: 12 }}
          interval={0}
          angle={-20}
          textAnchor="end"
          height={60}
        />
        <YAxis
          tick={{ fontSize: 12 }}
          tickFormatter={(value: number) => formatCurrency(value)}
        />
        <Tooltip formatter={(value) => formatCurrency(Number(value))} />
        <Bar
          dataKey="average_salary"
          name="Average salary"
          fill="#8b5cf6"
          radius={[4, 4, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
