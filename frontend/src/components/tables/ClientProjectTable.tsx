import { useState } from 'react'
import type { ClientProjectSummary } from '../../types/analytics'
import { formatCurrency } from '../../lib/format'

const INITIAL_ROWS = 8

/** Clients ranked by total project budget, top few first. */
export function ClientProjectTable({
  data,
}: {
  data: ClientProjectSummary[]
}) {
  const [showAll, setShowAll] = useState(false)
  const sorted = [...data].sort(
    (a, b) => (b.total_project_budget ?? -1) - (a.total_project_budget ?? -1),
  )
  const rows = showAll ? sorted : sorted.slice(0, INITIAL_ROWS)

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-slate-500">
            <th className="py-2 pr-4 font-medium">Client</th>
            <th className="py-2 pr-4 text-right font-medium">Projects</th>
            <th className="py-2 text-right font-medium">Total project budget</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.client_id} className="border-b border-slate-100 last:border-0">
              <td className="py-2 pr-4 text-slate-800">{row.client_name}</td>
              <td className="py-2 pr-4 text-right tabular-nums">{row.project_count}</td>
              <td className="py-2 text-right tabular-nums">
                {row.total_project_budget === null || row.currency === null
                  ? 'Several currencies'
                  : formatCurrency(row.total_project_budget, row.currency)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {data.length > INITIAL_ROWS && (
        <button
          type="button"
          onClick={() => setShowAll((value) => !value)}
          className="mt-3 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
        >
          {showAll ? `Show top ${INITIAL_ROWS} only` : `Show all ${data.length} clients`}
        </button>
      )}
    </div>
  )
}
