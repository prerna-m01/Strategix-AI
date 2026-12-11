export type StatusTone = 'good' | 'warning' | 'critical' | 'neutral' | 'info'

const TONE_CLASSES: Record<StatusTone, string> = {
  good: 'border-emerald-200 bg-emerald-50 text-emerald-800',
  warning: 'border-amber-200 bg-amber-50 text-amber-900',
  critical: 'border-red-200 bg-red-50 text-red-800',
  neutral: 'border-slate-200 bg-slate-50 text-slate-700',
  info: 'border-brand-200 bg-brand-50 text-brand-800',
}

const TONE_ICONS: Record<StatusTone, string> = {
  good: '✓',
  warning: '!',
  critical: '✕',
  neutral: '–',
  info: 'i',
}

/** Status is always icon + text, never colour alone. */
export function StatusBadge({
  tone,
  children,
}: {
  tone: StatusTone
  children: React.ReactNode
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${TONE_CLASSES[tone]}`}
    >
      <span aria-hidden="true" className="font-bold">
        {TONE_ICONS[tone]}
      </span>
      {children}
    </span>
  )
}
