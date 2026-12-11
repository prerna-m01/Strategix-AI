import type { ReactNode } from 'react'

interface SectionCardProps<T> {
  title: string
  description?: string
  loading: boolean
  error: string | null
  data: T[] | null
  emptyMessage?: string
  onRetry?: () => void
  children: (data: T[]) => ReactNode
}

/**
 * Every analytics section goes through this: it owns the
 * loading / error / empty-dataset states so each chart/table only
 * ever has to render the "happy path" for a non-empty array.
 */
export function SectionCard<T>({
  title,
  description,
  loading,
  error,
  data,
  emptyMessage,
  onRetry,
  children,
}: SectionCardProps<T>) {
  const headingId = `section-${title.replace(/\W+/g, '-').toLowerCase()}`

  return (
    <section
      aria-labelledby={headingId}
      aria-busy={loading}
      className="flex flex-col rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
    >
      <div className="mb-4">
        <h2 id={headingId} className="text-sm font-semibold text-slate-800">
          {title}
        </h2>
        {description && (
          <p className="mt-0.5 text-xs text-slate-500">{description}</p>
        )}
      </div>

      {loading && (
        <div className="space-y-2" role="status">
          <p className="text-sm text-slate-400">
            Loading…
          </p>
          <div aria-hidden="true" className="h-24 animate-pulse rounded-md bg-slate-100" />
        </div>
      )}

      {!loading && error && (
        <div className="flex flex-wrap items-center gap-3 rounded-md border border-red-200 bg-red-50 px-3 py-2">
          <p className="text-sm text-red-700">
            Couldn't load this data: {error}
          </p>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="rounded-md border border-red-300 bg-white px-2.5 py-1 text-xs font-medium text-red-700 hover:bg-red-100"
            >
              Retry
            </button>
          )}
        </div>
      )}

      {!loading && !error && data && data.length === 0 && (
        <p className="rounded-md border border-dashed border-slate-200 px-3 py-6 text-center text-sm text-slate-500">
          {emptyMessage ?? 'No data available yet.'}
        </p>
      )}

      {!loading && !error && data && data.length > 0 && (
        // flex-1: a chart grows to its row partner's height, so cards
        // side by side line up instead of leaving an empty gap.
        <div className="min-h-0 flex-1">{children(data)}</div>
      )}
    </section>
  )
}
