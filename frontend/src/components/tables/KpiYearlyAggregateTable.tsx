import type { KPIYearlyAggregate } from '../../types/analytics'
import { formatNumber } from '../../lib/format'

export function KpiYearlyAggregateTable({
  data,
}: {
  data: KPIYearlyAggregate[]
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-slate-500">
            <th className="py-2 pr-4 font-medium">Metric</th>
            <th className="py-2 pr-4 text-right font-medium">Year</th>
            <th className="py-2 pr-4 text-right font-medium">
              Data points
            </th>
            <th className="py-2 pr-4 text-right font-medium">Average</th>
            <th className="py-2 pr-4 text-right font-medium">Min</th>
            <th className="py-2 text-right font-medium">Max</th>
          </tr>
        </thead>
        <tbody>
          {data.map((row) => (
            <tr
              key={`${row.metric_name}-${row.year}`}
              className="border-b border-slate-100 last:border-0"
            >
              <td className="py-2 pr-4">{row.metric_name}</td>
              <td className="py-2 pr-4 text-right">{row.year}</td>
              <td className="py-2 pr-4 text-right">{row.data_points}</td>
              <td className="py-2 pr-4 text-right">
                {formatNumber(row.average_value)} {row.unit}
              </td>
              <td className="py-2 pr-4 text-right">
                {formatNumber(row.min_value)} {row.unit}
              </td>
              <td className="py-2 text-right">
                {formatNumber(row.max_value)} {row.unit}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
