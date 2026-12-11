export function RefreshButton({
  onClick,
  loading,
  label = 'Refresh',
}: {
  onClick: () => void
  loading: boolean
  label?: string
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={loading}
      className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 disabled:opacity-50"
    >
      <span aria-hidden="true" className={loading ? 'animate-spin' : ''}>
        ↻
      </span>
      {loading ? 'Refreshing…' : label}
    </button>
  )
}
