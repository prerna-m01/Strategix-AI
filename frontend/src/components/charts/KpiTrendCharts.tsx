import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { DepartmentKPI } from '../../types/analytics'
import { disambiguateLabel } from '../../lib/format'

const LINE_COLORS = [
  '#3b82f6',
  '#f59e0b',
  '#10b981',
  '#8b5cf6',
  '#ef4444',
]

/**
 * Different KPI metrics use different units (USD, %, headcount, ...),
 * so they are never plotted on one shared-scale chart — each
 * metric_name gets its own small chart, one line per department.
 */
export function KpiTrendCharts({ data }: { data: DepartmentKPI[] }) {
  const metricNames = [...new Set(data.map((row) => row.metric_name))]
  const allDepartmentNames = data.map((row) => row.department_name)

  return (
    <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
      {metricNames.map((metricName) => {
        const rowsForMetric = data.filter(
          (row) => row.metric_name === metricName,
        )
        const unit = rowsForMetric[0]?.unit ?? ''
        const departmentKeys = [
          ...new Set(
            rowsForMetric.map((row) =>
              disambiguateLabel(
                row.department_name,
                row.department_id,
                allDepartmentNames,
              ),
            ),
          ),
        ]

        const years = [...new Set(rowsForMetric.map((row) => row.year))].sort(
          (a, b) => a - b,
        )

        const chartData = years.map((year) => {
          const point: Record<string, number | string> = { year }

          for (const row of rowsForMetric) {
            if (row.year === year) {
              const key = disambiguateLabel(
                row.department_name,
                row.department_id,
                allDepartmentNames,
              )
              point[key] = row.metric_value
            }
          }

          return point
        })

        return (
          <div key={metricName}>
            <p className="mb-2 text-xs font-medium text-slate-500">
              {metricName} ({unit})
            </p>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="year" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                {departmentKeys.map((key, index) => (
                  <Line
                    key={key}
                    type="monotone"
                    dataKey={key}
                    stroke={LINE_COLORS[index % LINE_COLORS.length]}
                    connectNulls
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        )
      })}
    </div>
  )
}
