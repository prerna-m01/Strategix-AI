import { statusRank } from '../../lib/campaigns'
import { formatNumber, stageLabel } from '../../lib/format'

/**
 * A handful of stage counts (e.g. Not started / Running / Finished) as
 * number tiles: easier to read than a chart with three or four bars.
 */
export function StageStrip({
  title,
  items,
}: {
  title: string
  items: { status: string; count: number }[]
}) {
  const ordered = [...items].sort((a, b) => statusRank(a.status) - statusRank(b.status))
  const total = ordered.reduce((sum, item) => sum + item.count, 0)

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <p className="mb-3 text-sm font-semibold text-slate-800">{title}</p>
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {ordered.map((item) => (
          <div key={item.status} className="rounded-lg bg-slate-50 px-3 py-2">
            <dt className="text-xs font-medium text-slate-500">{stageLabel(item.status)}</dt>
            <dd className="text-xl font-semibold tabular-nums text-slate-900">
              {formatNumber(item.count)}
              {total > 0 && (
                <span className="ml-1.5 text-xs font-normal text-slate-500">
                  {Math.round((item.count / total) * 100)}%
                </span>
              )}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
