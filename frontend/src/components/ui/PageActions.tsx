import { RefreshButton } from './RefreshButton'

/** Refresh control plus when the data on screen was fetched. */
export function PageActions({
  loading,
  lastUpdated,
  onRefresh,
}: {
  loading: boolean
  lastUpdated: Date | null
  onRefresh: () => void
}) {
  return (
    <div className="flex items-center gap-3">
      {lastUpdated && (
        <span className="hidden text-xs text-slate-500 md:inline">
          Fetched {lastUpdated.toLocaleTimeString()}
        </span>
      )}
      <RefreshButton onClick={onRefresh} loading={loading} />
    </div>
  )
}
