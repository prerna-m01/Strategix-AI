import { downloadExecutiveReport } from '../api/analytics'
import { useQuestion } from '../hooks/useQuestion'

/** Saves the Overview page as a Markdown report, in one click. */
export function ExportReportButton() {
  const { loading, error, submit } = useQuestion<void, void>(downloadExecutiveReport)

  return (
    <div className="flex items-center gap-3">
      {error && (
        <p role="alert" className="text-sm text-red-700">
          Report not saved: {error}
        </p>
      )}
      <button
        type="button"
        disabled={loading}
        onClick={() => void submit()}
        className="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
      >
        {loading ? 'Preparing…' : 'Export report'}
      </button>
    </div>
  )
}
