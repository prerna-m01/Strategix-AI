import type { CampaignBudgetVsRevenue } from '../../types/analytics'
import { formatCurrency, formatRoi } from '../../lib/format'

export function CampaignTable({
  data,
}: {
  data: CampaignBudgetVsRevenue[]
}) {
  return (
    <div className="overflow-x-auto">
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
          {data.map((row) => (
            <tr
              key={row.campaign_id}
              className="border-b border-slate-100 last:border-0"
            >
              <td className="py-2 pr-4">{row.campaign_name}</td>
              <td className="py-2 pr-4 text-slate-500">
                {row.project_name}
              </td>
              <td className="py-2 pr-4 text-slate-500">{row.status}</td>
              <td className="py-2 pr-4 text-right">
                {formatCurrency(row.budget)}
              </td>
              <td className="py-2 pr-4 text-right">
                {formatCurrency(row.revenue_generated)}
              </td>
              <td
                className={`py-2 pr-4 text-right ${
                  row.net_return >= 0 ? 'text-emerald-600' : 'text-red-600'
                }`}
              >
                {formatCurrency(row.net_return)}
              </td>
              <td className="py-2 text-right text-slate-500">
                {formatRoi(row.roi_percent)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
