import type { ReactNode } from 'react'
import type { StatusTone } from './StatusBadge'

const TONE_CLASSES: Record<StatusTone, string> = {
  good: 'border-emerald-200 bg-emerald-50 text-emerald-900',
  warning: 'border-amber-200 bg-amber-50 text-amber-900',
  critical: 'border-red-200 bg-red-50 text-red-900',
  neutral: 'border-slate-200 bg-white text-slate-700',
  info: 'border-brand-200 bg-brand-50 text-brand-900',
}

export function Notice({
  tone = 'info',
  title,
  children,
}: {
  tone?: StatusTone
  title?: string
  children: ReactNode
}) {
  return (
    <div
      role={tone === 'critical' ? 'alert' : 'note'}
      className={`rounded-lg border px-4 py-3 text-sm ${TONE_CLASSES[tone]}`}
    >
      {title && <p className="mb-1 font-semibold">{title}</p>}
      <div className="leading-relaxed">{children}</div>
    </div>
  )
}
