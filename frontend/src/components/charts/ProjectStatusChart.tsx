import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { ProjectCountByStatus } from '../../types/analytics'

export function ProjectStatusChart({
  data,
}: {
  data: ProjectCountByStatus[]
}) {
  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data} layout="vertical">
        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
        <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
        <YAxis
          type="category"
          dataKey="status"
          width={100}
          tick={{ fontSize: 12 }}
        />
        <Tooltip />
        <Bar
          dataKey="project_count"
          name="Projects"
          fill="#0ea5e9"
          radius={[0, 4, 4, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
