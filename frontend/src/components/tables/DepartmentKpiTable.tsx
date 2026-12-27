import type { DepartmentKPI } from '../../types/analytics'
import {
  disambiguateLabel,
  formatAmount,
  formatCompact,
  formatCurrency,
  formatMoneyCompact,
  formatNumber,
  isCurrencyUnit,
} from '../../lib/format'

// Most familiar metrics first; anything else follows alphabetically.
const METRIC_ORDER = ['Revenue', 'Operating Margin', 'Client Retention Rate', 'Headcount']

function formatKpi(row: DepartmentKPI): { text: string; exact?: string } {
  if (row.unit === '%') return { text: `${formatNumber(row.metric_value)}%` }
  if (row.unit === 'count') return { text: formatNumber(row.metric_value) }
  if (isCurrencyUnit(row.unit)) {
    return {
      text: formatMoneyCompact(row.metric_value, row.unit),
      exact: formatCurrency(row.metric_value, row.unit),
    }
  }
  if (Math.abs(row.metric_value) >= 100_000) {
    return {
      text: `${formatCompact(row.metric_value)} ${row.unit}`,
      exact: `${formatAmount(row.metric_value)} ${row.unit}`,
    }
  }
  return { text: `${formatNumber(row.metric_value)} ${row.unit}` }
}

/**
 * Latest KPI values as one row per department and one column per
 * metric, so a department's results read across a single line. A value
 * from an older year than the rest of the table is marked with its year.
 */
export function DepartmentKpiTable({ data }: { data: DepartmentKPI[] }) {
  const entries = data.map((row) => ({ name: row.department_name, id: row.department_id }))
  const latestYear = Math.max(...data.map((row) => row.year))

  const metrics = [...new Set(data.map((row) => row.metric_name))].sort((a, b) => {
    const rank = (name: string) =>
      METRIC_ORDER.includes(name) ? METRIC_ORDER.indexOf(name) : METRIC_ORDER.length
    return rank(a) - rank(b) || a.localeCompare(b)
  })

  const departments = new Map<number, { label: string; cells: Map<string, DepartmentKPI> }>()
  for (const row of data) {
    const department = departments.get(row.department_id) ?? {
      label: disambiguateLabel(row.department_name, row.department_id, entries),
      cells: new Map<string, DepartmentKPI>(),
    }
    department.cells.set(row.metric_name, row)
    departments.set(row.department_id, department)
  }

  // Departments with revenue first (largest first), then the rest by name.
  const rows = [...departments.values()].sort((a, b) => {
    const revenueA = a.cells.get('Revenue')?.metric_value ?? -1
    const revenueB = b.cells.get('Revenue')?.metric_value ?? -1
    return revenueB - revenueA || a.label.localeCompare(b.label)
  })

  return (
    <div className="overflow-x-auto">
      <p className="mb-2 text-xs text-slate-500">
        Figures for {latestYear} unless a year is shown. A dash means the department does not
        report that measure.
      </p>
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-slate-500">
            <th className="py-2 pr-4 font-medium">Department</th>
            {metrics.map((metric) => (
              <th key={metric} className="py-2 pr-4 text-right font-medium last:pr-0">
                {metric}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((department) => (
            <tr key={department.label} className="border-b border-slate-100 last:border-0">
              <td className="py-2 pr-4 font-medium text-slate-800">{department.label}</td>
              {metrics.map((metric) => {
                const cell = department.cells.get(metric)
                if (!cell) {
                  return (
                    <td key={metric} className="py-2 pr-4 text-right text-slate-300 last:pr-0">
                      <span aria-label="Not reported">—</span>
                    </td>
                  )
                }
                const value = formatKpi(cell)
                return (
                  <td
                    key={metric}
                    className="py-2 pr-4 text-right tabular-nums text-slate-700 last:pr-0"
                    title={value.exact}
                  >
                    {value.text}
                    {cell.year !== latestYear && (
                      <span className="ml-1 text-xs text-slate-400">({cell.year})</span>
                    )}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
