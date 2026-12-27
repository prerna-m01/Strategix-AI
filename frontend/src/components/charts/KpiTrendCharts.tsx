import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AXIS_TICK, GRID_COLOR, SERIES_COLORS, TOOLTIP_STYLE } from '../../lib/chartTheme'
import type { DepartmentKPI } from '../../types/analytics'
import {
  disambiguateLabel,
  formatAmount,
  formatCompact,
  formatCurrency,
  formatMoneyCompact,
  isCurrencyUnit,
} from '../../lib/format'


/**
 * Different KPI metrics use different units (USD, %, headcount, ...),
 * so they are never plotted on one shared-scale chart — each
 * metric_name gets its own small chart, one line per department.
 */
export function KpiTrendCharts({ data }: { data: DepartmentKPI[] }) {
  const metricNames = [...new Set(data.map((row) => row.metric_name))]
  const allDepartmentNames = data.map((row) => ({
    name: row.department_name,
    id: row.department_id,
  }))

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
                <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} vertical={false} />
                <XAxis dataKey="year" tick={AXIS_TICK} />
                <YAxis
                  tick={AXIS_TICK}
                  width={48}
                  // Percentages sit in a narrow band (e.g. 84-95%); zoom to it
                  // so year-to-year changes are visible. Lines, not bars, so a
                  // non-zero baseline does not exaggerate.
                  domain={
                    unit === '%'
                      ? [
                          (min: number) => Math.max(0, Math.floor(min - 3)),
                          (max: number) => Math.min(100, Math.ceil(max + 3)),
                        ]
                      : undefined
                  }
                  tickFormatter={(value: number) =>
                    isCurrencyUnit(unit) ? formatMoneyCompact(value, unit) : formatCompact(value)
                  }
                />
                <Tooltip
                  contentStyle={TOOLTIP_STYLE}
                  formatter={(value) =>
                    isCurrencyUnit(unit) ? formatCurrency(Number(value), unit) : formatAmount(Number(value))
                  }
                />
                {departmentKeys.length > 1 && <Legend wrapperStyle={{ fontSize: 12 }} />}
                {departmentKeys.map((key, index) => (
                  <Line
                    key={key}
                    type="monotone"
                    dataKey={key}
                    stroke={SERIES_COLORS[index] ?? '#64748b'}
                    strokeWidth={2}
                    dot={{ r: 4 }}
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
