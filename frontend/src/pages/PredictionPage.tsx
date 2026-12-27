import { getCampaignRevenueModelStatus } from '../api/ai'
import { RevenueEstimator } from '../components/RevenueEstimator'
import { AppShell } from '../components/layout/AppShell'
import { Notice } from '../components/ui/Notice'
import { PageActions } from '../components/ui/PageActions'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useApiData } from '../hooks/useAnalyticsData'
import { formatCurrency, formatNumber } from '../lib/format'
import type { CampaignRevenueModelStatus } from '../types/ai'

function DataProgress({ status }: { status: CampaignRevenueModelStatus }) {
  const { row_count, minimum_required, recommended_for_production } = status
  const percent = Math.min((row_count / recommended_for_production) * 100, 100)
  const minimumMark = (minimum_required / recommended_for_production) * 100

  return (
    <div>
      <div className="mb-2 flex flex-wrap justify-between gap-2 text-sm">
        <span className="font-medium text-slate-800">
          {formatNumber(row_count)} usable campaign row(s)
        </span>
        <span className="text-slate-500">
          minimum {minimum_required} · recommended {recommended_for_production}+
        </span>
      </div>
      <div
        role="progressbar"
        aria-label="Usable campaign rows toward the recommended amount"
        aria-valuemin={0}
        aria-valuemax={recommended_for_production}
        aria-valuenow={row_count}
        className="relative h-3 rounded-full bg-slate-100"
      >
        <div
          className="h-3 rounded-full bg-[#2a78d6]"
          style={{ width: `${percent}%` }}
        />
        <div
          aria-hidden="true"
          className="absolute top-[-4px] h-5 w-0.5 bg-slate-500"
          style={{ left: `${minimumMark}%` }}
        />
      </div>
      <p className="mt-1 text-xs text-slate-500">
        The marker shows the minimum needed to attempt a train/test split.
      </p>
    </div>
  )
}

function Metric({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-lg border border-slate-200 p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 text-xl font-semibold tabular-nums text-slate-900">{value}</p>
      <p className="mt-0.5 text-xs text-slate-400">{hint}</p>
    </div>
  )
}

export function PredictionPage() {
  const model = useApiData(getCampaignRevenueModelStatus)
  const status = model.data

  return (
    <AppShell
      current="/prediction"
      actions={
        <PageActions loading={model.loading} lastUpdated={model.lastUpdated} onRefresh={model.reload} />
      }
    >
      <div className="space-y-6">
        {model.loading && !status && (
          <p role="status" className="rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-500">
            Running the model pipeline against the current data…
          </p>
        )}

        {model.error && (
          <Notice tone="critical" title="Model status unavailable">
            {model.error}{' '}
            <button type="button" onClick={model.reload} className="font-medium underline">
              Retry
            </button>
          </Notice>
        )}

        {status && (
          <>
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-base font-semibold text-slate-900">{status.use_case}</h2>
                  <p className="text-sm text-slate-500">
                    {status.problem_type} · target <code>{status.target}</code> · {status.model_type}
                  </p>
                </div>
                {status.status === 'trained' ? (
                  <StatusBadge tone="good">Model trained</StatusBadge>
                ) : (
                  <StatusBadge tone="warning">Insufficient data, not trained</StatusBadge>
                )}
              </div>
              <DataProgress status={status} />
              <p className="mt-4 text-sm leading-relaxed text-slate-700">{status.message}</p>
            </section>

            {status.metrics ? (
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="mb-1 text-sm font-semibold text-slate-800">Held-out evaluation</h2>
                <p className="mb-4 text-xs text-slate-500">
                  Tested on {status.metrics.n_test} finished campaigns it had not seen (trained on{' '}
                  {status.metrics.n_train}), next to always guessing the average on the same campaigns.
                </p>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  <Metric
                    label="Typical error (MAE)"
                    value={formatCurrency(status.metrics.mae, 'USD')}
                    hint={status.baseline_metrics ? `Average guess: ${formatCurrency(status.baseline_metrics.mae, 'USD')}` : 'Mean absolute error'}
                  />
                  <Metric
                    label="RMSE"
                    value={formatCurrency(status.metrics.rmse, 'USD')}
                    hint={status.baseline_metrics ? `Average guess: ${formatCurrency(status.baseline_metrics.rmse, 'USD')}` : 'Root mean squared error'}
                  />
                  <Metric
                    label="R²"
                    value={status.metrics.r2 === null ? 'N/A' : status.metrics.r2.toFixed(2)}
                    hint={status.metrics.r2 === null ? 'Undefined for < 2 test rows' : 'Share of variation explained'}
                  />
                </div>
              </section>
            ) : (
              <Notice tone="neutral" title="No evaluation metrics">
                Metrics are only reported after a model has actually been trained and tested.
                None are shown because none exist.
              </Notice>
            )}

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="mb-1 text-sm font-semibold text-slate-800">Features used</h2>
                <p className="mb-3 text-xs text-slate-500">Known when a campaign launches.</p>
                <ul className="flex flex-wrap gap-2">
                  {status.features.map((feature) => (
                    <li key={feature}>
                      <code className="rounded bg-brand-50 px-2 py-1 text-xs text-brand-800">{feature}</code>
                    </li>
                  ))}
                </ul>
              </section>
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="mb-1 text-sm font-semibold text-slate-800">Excluded columns</h2>
                <p className="mb-3 text-xs text-slate-500">
                  Identifiers, lifecycle status, and values derived from revenue (which would leak the answer).
                </p>
                <ul className="flex flex-wrap gap-2">
                  {status.excluded_columns.map((column) => (
                    <li key={column}>
                      <code className="rounded bg-slate-100 px-2 py-1 text-xs text-slate-700">{column}</code>
                    </li>
                  ))}
                </ul>
              </section>
            </div>

            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="mb-4 text-sm font-semibold text-slate-800">Estimate a campaign</h2>
              <RevenueEstimator />
            </section>
          </>
        )}
      </div>
    </AppShell>
  )
}
