import type { DepartmentKPI } from '../../types/analytics'
import { disambiguateLabel, formatNumber } from '../../lib/format'

export function DepartmentKpiTable({ data }: { data: DepartmentKPI[] }) {
  const allDepartmentNames = data.map((row) => ({
    name: row.department_name,
    id: row.department_id,
  }))

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-slate-500">
            <th className="py-2 pr-4 font-medium">Department</th>
            <th className="py-2 pr-4 font-medium">Metric</th>
            <th className="py-2 pr-4 text-right font-medium">Year</th>
            <th className="py-2 text-right font-medium">Value</th>
          </tr>
        </thead>
        <tbody>
          {data.map((row) => (
            <tr
              key={`${row.department_id}-${row.metric_name}`}
              className="border-b border-slate-100 last:border-0"
            >
              <td className="py-2 pr-4">
                {disambiguateLabel(
                  row.department_name,
                  row.department_id,
                  allDepartmentNames,
                )}
              </td>
              <td className="py-2 pr-4">{row.metric_name}</td>
              <td className="py-2 pr-4 text-right">{row.year}</td>
              <td className="py-2 text-right">
                {formatNumber(row.metric_value)} {row.unit}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
