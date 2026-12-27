import { useState } from 'react'
import type { Alert } from '../types/analytics'
import { StatusBadge, type StatusTone } from './ui/StatusBadge'

const INITIAL_ROWS = 3

const SEVERITY: Record<Alert['severity'], { tone: StatusTone; label: string }> = {
  high: { tone: 'critical', label: 'High' },
  medium: { tone: 'warning', label: 'Medium' },
  low: { tone: 'neutral', label: 'Low' },
}

/** Alerts grouped by the rule that found them, the most serious first. */
export function AlertsPanel({ alerts }: { alerts: Alert[] }) {
  const groups = new Map<string, Alert[]>()
  for (const alert of alerts) {
    groups.set(alert.rule, [...(groups.get(alert.rule) ?? []), alert])
  }

  return (
    <div className="grid grid-cols-1 gap-x-8 gap-y-6 lg:grid-cols-2">
      {[...groups.entries()].map(([rule, items]) => (
        <AlertGroup key={rule} alerts={items} />
      ))}
    </div>
  )
}

function AlertGroup({ alerts }: { alerts: Alert[] }) {
  const [showAll, setShowAll] = useState(false)
  const rows = showAll ? alerts : alerts.slice(0, INITIAL_ROWS)

  return (
    <section>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <h3 className="text-sm font-medium text-slate-800">
          {alerts[0].rule_title} ({alerts.length})
        </h3>
        <StatusBadge tone={alerts[0].kind === 'opportunity' ? 'good' : 'neutral'}>
          {alerts[0].kind === 'opportunity' ? 'Opportunity' : 'Risk'}
        </StatusBadge>
      </div>
      <ul className="divide-y divide-slate-100 rounded-lg border border-slate-200">
        {rows.map((alert) => (
          <li key={alert.entity_id}>
            <a
              href={`#/records?type=${alert.entity}&id=${alert.entity_id}`}
              className="flex items-start gap-3 px-3 py-2 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-brand-600"
            >
              <span className="min-w-0 flex-1">
                <span className="block text-sm font-medium text-brand-700">{alert.title}</span>
                <span className="block text-xs text-slate-600">{alert.detail}</span>
              </span>
              <StatusBadge tone={SEVERITY[alert.severity].tone}>
                {SEVERITY[alert.severity].label}
              </StatusBadge>
            </a>
          </li>
        ))}
      </ul>
      {alerts.length > INITIAL_ROWS && (
        <button
          type="button"
          onClick={() => setShowAll((value) => !value)}
          className="mt-2 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
        >
          {showAll ? 'Show fewer' : `Show all ${alerts.length}`}
        </button>
      )}
    </section>
  )
}
