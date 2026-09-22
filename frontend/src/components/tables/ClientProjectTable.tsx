import type { ClientProjectSummary } from '../../types/analytics'
import { formatCurrency } from '../../lib/format'

export function ClientProjectTable({
  data,
}: {
  data: ClientProjectSummary[]
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-slate-500">
            <th className="py-2 pr-4 font-medium">Client</th>
            <th className="py-2 pr-4 text-right font-medium">
              Projects
            </th>
            <th className="py-2 text-right font-medium">
              Total project budget
            </th>
          </tr>
        </thead>
        <tbody>
          {data.map((row) => (
            <tr
              key={row.client_id}
              className="border-b border-slate-100 last:border-0"
            >
              <td className="py-2 pr-4">{row.client_name}</td>
              <td className="py-2 pr-4 text-right">
                {row.project_count}
              </td>
              <td className="py-2 text-right">
                {formatCurrency(row.total_project_budget)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
