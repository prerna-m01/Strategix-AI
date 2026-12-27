import { useState } from 'react'
import type { CampaignBudgetVsRevenue } from '../../types/analytics'
import { formatCurrency, formatRoi, stageLabel } from '../../lib/format'

const INITIAL_ROWS = 15

export function CampaignTable({
  data,
}: {
  data: CampaignBudgetVsRevenue[]
}) {
  const [showAll, setShowAll] = useState(false)
  const sorted = [...data].sort((a, b) => b.revenue_generated - a.revenue_generated)
  const rows = showAll ? sorted : sorted.slice(0, INITIAL_ROWS)

  return (
    <div className="overflow-x-auto">
      <p className="mb-2 text-xs text-slate-500">
        {showAll || data.length <= INITIAL_ROWS
          ? `All ${data.length} campaigns, highest revenue first.`
          : `Top ${INITIAL_ROWS} of ${data.length} campaigns by revenue.`}
      </p>
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-slate-500">
            <th className="py-2 pr-4 font-medium">Campaign</th>
            <th className="py-2 pr-4 font-medium">Project</th>
            <th className="py-2 pr-4 font-medium">Status</th>
            <th className="py-2 pr-4 text-right font-medium">Budget</th>
            <th className="py-2 pr-4 text-right font-medium">Revenue</th>
            <th className="py-2 pr-4 text-right font-medium">
              Net return
            </th>
            <th className="py-2 text-right font-medium">ROI</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={row.campaign_id}
              className="border-b border-slate-100 last:border-0"
            >
              <td className="py-2 pr-4">{row.campaign_name}</td>
              <td className="py-2 pr-4 text-slate-500">
                {row.project_name}
              </td>
              <td className="py-2 pr-4 text-slate-500">{stageLabel(row.status)}</td>
              <td className="py-2 pr-4 text-right">
                {formatCurrency(row.budget, row.currency)}
              </td>
              <td className="py-2 pr-4 text-right">
                {formatCurrency(row.revenue_generated, row.currency)}
              </td>
              <td
                className={`py-2 pr-4 text-right ${
                  row.net_return >= 0 ? 'text-emerald-600' : 'text-red-600'
                }`}
              >
                {formatCurrency(row.net_return, row.currency)}
              </td>
              <td className="py-2 text-right text-slate-500">
                {formatRoi(row.roi_percent)}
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
          {showAll ? `Show top ${INITIAL_ROWS} only` : `Show all ${data.length} campaigns`}
        </button>
      )}
    </div>
  )
}
