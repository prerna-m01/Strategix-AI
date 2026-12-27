import type { ReactNode } from 'react'
import { groupByCurrency } from '../../lib/campaigns'

/**
 * Renders one chart per currency, since bars in different currencies
 * cannot share an axis. With a single currency (the usual case) the
 * chart fills its card as if this wrapper were not there.
 */
export function ByCurrency<T extends { currency: string }>({
  data,
  children,
}: {
  data: T[]
  children: (rows: T[], currency: string) => ReactNode
}) {
  const groups = groupByCurrency(data)
  if (groups.length === 1) return children(groups[0][1], groups[0][0])

  return (
    <div className="space-y-6">
      {groups.map(([currency, rows]) => (
        <div key={currency}>
          <p className="mb-2 text-xs font-medium text-slate-500">Amounts in {currency}</p>
          {children(rows, currency)}
        </div>
      ))}
    </div>
  )
}
