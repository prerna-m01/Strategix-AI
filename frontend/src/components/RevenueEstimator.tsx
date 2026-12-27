import { useState, type FormEvent } from 'react'
import { estimateCampaignRevenue, getCampaignRevenueModelStatus } from '../api/ai'
import { useApiData } from '../hooks/useAnalyticsData'
import { useQuestion } from '../hooks/useQuestion'
import { formatCurrency, formatMoneyCompact, formatRate } from '../lib/format'
import type { RevenueEstimateInput } from '../types/ai'

// The model is trained on US dollar campaigns only (backend/app/ml/features.py).
const MODEL_CURRENCY = 'USD'

const FEATURE_NAMES: Record<string, string> = {
  budget: 'budget',
  campaign_type: 'channel',
  project_type: 'type of project',
  client_industry: "client's industry",
}

function Select({
  id,
  label,
  value,
  options,
  onChange,
}: {
  id: string
  label: string
  value: string
  options: string[]
  onChange: (value: string) => void
}) {
  return (
    <div className="min-w-0">
      <label htmlFor={id} className="mb-1 block text-xs font-medium text-slate-600">
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
      >
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </div>
  )
}

/**
 * Estimate a campaign's revenue from the trained model, with a likely
 * range. Shows the model's tested accuracy first, so the number is read
 * with the right amount of trust.
 */
export function RevenueEstimator() {
  const status = useApiData(getCampaignRevenueModelStatus)
  const estimate = useQuestion<Awaited<ReturnType<typeof estimateCampaignRevenue>>, RevenueEstimateInput>(
    estimateCampaignRevenue,
  )
  const options = status.data?.feature_options ?? {}
  const [form, setForm] = useState<RevenueEstimateInput | null>(null)

  if (status.loading) {
    return <p className="text-sm text-slate-500">Loading the revenue model…</p>
  }
  if (status.error || !status.data) {
    return <p className="text-sm text-slate-500">The revenue model is not available right now.</p>
  }
  if (!status.data.prediction_available) {
    return <p className="text-sm text-slate-600">{status.data.prediction_unavailable_reason}</p>
  }

  const values: RevenueEstimateInput = form ?? {
    budget: 200_000,
    campaign_type: options.campaign_type?.[0] ?? '',
    project_type: options.project_type?.[0] ?? '',
    client_industry: options.client_industry?.[0] ?? '',
  }
  const update = (patch: Partial<RevenueEstimateInput>) => setForm({ ...values, ...patch })
  const { metrics, baseline_metrics: baseline, drivers } = status.data

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (values.budget > 0) void estimate.submit(values)
  }

  const result = estimate.data
  const improvement =
    metrics && baseline && baseline.mae > 0 ? Math.round((1 - metrics.mae / baseline.mae) * 100) : null

  return (
    <div className="space-y-4">
      {metrics && (
        <p className="text-sm text-slate-600">
          Tested on {metrics.n_test} past campaigns it had not seen: typical error{' '}
          {formatMoneyCompact(metrics.mae, MODEL_CURRENCY)}
          {improvement !== null && <>, {improvement}% smaller than guessing the average</>}.
          {drivers.length > 0 && (
            <>
              {' '}
              Biggest factors: {drivers
                .slice(0, 2)
                .map((driver) => `${FEATURE_NAMES[driver.feature] ?? driver.feature} (${Math.round(driver.importance * 100)}%)`)
                .join(' and ')}
              .
            </>
          )}
        </p>
      )}

      <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5 lg:items-end">
        <div className="min-w-0">
          <label htmlFor="estimate-budget" className="mb-1 block text-xs font-medium text-slate-600">
            Budget ({MODEL_CURRENCY})
          </label>
          <input
            id="estimate-budget"
            type="number"
            min={1000}
            step={1000}
            required
            value={values.budget}
            onChange={(event) => update({ budget: Number(event.target.value) })}
            className="w-full rounded-md border border-slate-300 px-2.5 py-2 text-sm tabular-nums focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
          />
        </div>
        <Select
          id="estimate-channel"
          label="Channel"
          value={values.campaign_type}
          options={options.campaign_type ?? []}
          onChange={(value) => update({ campaign_type: value })}
        />
        <Select
          id="estimate-project-type"
          label="Type of project"
          value={values.project_type}
          options={options.project_type ?? []}
          onChange={(value) => update({ project_type: value })}
        />
        <Select
          id="estimate-industry"
          label="Client's industry"
          value={values.client_industry}
          options={options.client_industry ?? []}
          onChange={(value) => update({ client_industry: value })}
        />
        <button
          type="submit"
          disabled={estimate.loading}
          className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
        >
          {estimate.loading ? 'Estimating…' : 'Estimate revenue'}
        </button>
      </form>

      <div aria-live="polite">
        {estimate.error && <p className="text-sm text-red-700">{estimate.error}</p>}
        {result && (
          <div className="flex flex-wrap items-baseline gap-x-6 gap-y-1 rounded-lg bg-brand-50 px-4 py-3">
            <p className="text-sm text-slate-700">
              Expected revenue{' '}
              <span className="text-xl font-semibold tabular-nums text-slate-900">
                {formatCurrency(result.estimate, result.currency)}
              </span>
            </p>
            <p className="text-sm text-slate-600">
              Likely between {formatCurrency(result.low, result.currency)} and{' '}
              {formatCurrency(result.high, result.currency)}
            </p>
            <p className="text-sm text-slate-600">
              That is {formatRate(result.estimate / values.budget, result.currency)} back for every $1 spent
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
