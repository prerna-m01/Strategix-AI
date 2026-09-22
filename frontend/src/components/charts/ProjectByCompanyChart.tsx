import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { ProjectCountByCompany } from '../../types/analytics'
import { disambiguateLabel } from '../../lib/format'

export function ProjectByCompanyChart({
  data,
}: {
  data: ProjectCountByCompany[]
}) {
  const allNames = data.map((row) => row.company_name)

  const chartData = data.map((row) => ({
    label: disambiguateLabel(row.company_name, row.company_id, allNames),
    project_count: row.project_count,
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
          height={70}
        />
        <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
        <Tooltip />
        <Bar
          dataKey="project_count"
          name="Projects"
          fill="#f59e0b"
          radius={[4, 4, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
