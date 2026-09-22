import type { ReactNode } from 'react'

interface SectionCardProps<T> {
  title: string
  loading: boolean
  error: string | null
  data: T[] | null
  emptyMessage?: string
  children: (data: T[]) => ReactNode
}

/**
 * Every analytics section goes through this: it owns the
 * loading / error / empty-dataset states so each chart/table only
 * ever has to render the "happy path" for a non-empty array.
 */
export function SectionCard<T>({
  title,
  loading,
  error,
  data,
  emptyMessage,
  children,
}: SectionCardProps<T>) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-3 text-sm font-semibold text-slate-700">
        {title}
      </h2>

      {loading && (
        <p className="text-sm text-slate-400">Loading…</p>
      )}

      {!loading && error && (
        <p className="text-sm text-red-600">
          Couldn't load this data: {error}
        </p>
      )}

      {!loading && !error && data && data.length === 0 && (
        <p className="text-sm text-slate-400">
          {emptyMessage ?? 'No data available yet.'}
        </p>
      )}

      {!loading && !error && data && data.length > 0 && children(data)}
    </section>
  )
}
