import { getSystemStatus } from '../api/ai'
import { AppShell } from '../components/layout/AppShell'
import { Notice } from '../components/ui/Notice'
import { PageActions } from '../components/ui/PageActions'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useApiData } from '../hooks/useAnalyticsData'
import { formatNumber } from '../lib/format'

const TABLE_LABELS: Record<string, string> = {
  companies: 'Companies',
  departments: 'Departments',
  employees: 'Employees',
  clients: 'Clients',
  projects: 'Projects',
  campaigns: 'Campaigns',
  business_kpis: 'Business KPIs',
}

export function SystemPage() {
  const system = useApiData(getSystemStatus)
  const status = system.data

  return (
    <AppShell
      current="/system"
      actions={
        <PageActions loading={system.loading} lastUpdated={system.lastUpdated} onRefresh={system.reload} />
      }
    >
      <div className="space-y-6">
        {system.loading && !status && (
          <p role="status" className="rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-500">
            Checking the database, data sources and features…
          </p>
        )}

        {system.error && (
          <Notice tone="critical" title="Status unavailable">
            {system.error}{' '}
            <button type="button" onClick={system.reload} className="font-medium underline">
              Retry
            </button>
          </Notice>
        )}

        {status && (
          <>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Database</p>
                <div className="mt-2">
                  <StatusBadge tone={status.database === 'connected' ? 'good' : 'critical'}>
                    {status.database}
                  </StatusBadge>
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Schema revision</p>
                <p className="mt-1 font-mono text-sm text-slate-800">{status.alembic_revision ?? 'unknown'}</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Application</p>
                <p className="mt-1 text-sm text-slate-800">
                  {status.app_name} {status.app_version} · {status.environment}
                </p>
              </div>
            </div>

            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="mb-3 text-sm font-semibold text-slate-800">Feature availability</h2>
              <ul className="divide-y divide-slate-100">
                {status.features.map((feature) => (
                  <li key={feature.name} className="flex flex-wrap items-start justify-between gap-3 py-3">
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium text-slate-800">{feature.name}</p>
                      <p className="text-xs leading-relaxed text-slate-500">{feature.detail}</p>
                    </div>
                    <StatusBadge tone={feature.available ? 'good' : 'warning'}>
                      {feature.available ? 'Available' : 'Unavailable'}
                    </StatusBadge>
                  </li>
                ))}
              </ul>
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="mb-3 text-sm font-semibold text-slate-800">Data loaded</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <caption className="sr-only">Row counts per table</caption>
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th scope="col" className="py-2 pr-4 font-medium">Table</th>
                      <th scope="col" className="py-2 pr-4 text-right font-medium">Rows</th>
                      <th scope="col" className="py-2 pr-4 text-right font-medium">Of which demo</th>
                      <th scope="col" className="py-2 text-right font-medium">Rows in source CSV</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(status.table_row_counts).map(([table, count]) => (
                      <tr key={table} className="border-b border-slate-100 last:border-0">
                        <th scope="row" className="py-2 pr-4 font-normal">{TABLE_LABELS[table] ?? table}</th>
                        <td className="py-2 pr-4 text-right tabular-nums">{formatNumber(count)}</td>
                        <td className="py-2 pr-4 text-right tabular-nums text-slate-500">
                          {formatNumber(status.demo_row_counts[table] ?? 0)}
                        </td>
                        <td className="py-2 text-right tabular-nums text-slate-500">
                          {table in status.etl.source_record_counts
                            ? formatNumber(status.etl.source_record_counts[table])
                            : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="mt-2 text-xs text-slate-500">
                “—” means the source file could not be validated.
              </p>
            </section>

            <section className="space-y-3">
              <h2 className="text-sm font-semibold text-slate-800">Data load (ETL) readiness</h2>
              <Notice tone={status.etl.ready ? 'good' : 'warning'} title={status.etl.ready ? 'Ready to load' : 'Load would stop'}>
                <p>{status.etl.message}</p>
                {status.duplicate_company_names.length > 0 && (
                  <p className="mt-2">
                    Company names shared by more than one record:{' '}
                    <strong>{status.duplicate_company_names.join(', ')}</strong>. Resolving them
                    (choosing which record to keep) is a data decision. The application never
                    merges or deletes records itself.
                  </p>
                )}
                <p className="mt-2">
                  Run the load from the repository root with{' '}
                  <code className="rounded bg-white/70 px-1">uv run python -m backend.app.etl.orchestrator</code>.
                  Optional synthetic demo data:{' '}
                  <code className="rounded bg-white/70 px-1">uv run python -m backend.app.etl.demo_seed --apply</code>{' '}
                  (labelled, removable with <code className="rounded bg-white/70 px-1">--remove</code>).
                </p>
              </Notice>
            </section>
          </>
        )}
      </div>
    </AppShell>
  )
}
