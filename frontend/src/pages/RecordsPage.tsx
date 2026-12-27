import { useCallback, useMemo, useState } from 'react'
import { getCurrentUser } from '../api/auth'
import { listRecords } from '../api/records'
import { AppShell } from '../components/layout/AppShell'
import { RecordForm } from '../components/RecordForm'
import { SectionCard } from '../components/SectionCard'
import { RecordTable } from '../components/tables/RecordTable'
import { RefreshButton } from '../components/ui/RefreshButton'
import { useApiData } from '../hooks/useAnalyticsData'
import {
  ENTITIES,
  RECORD_TABS,
  referencedEntities,
  type Entity,
  type EntityKey,
  type RecordRow,
  type References,
} from '../lib/records'
import { useRouteParams } from '../lib/routes'

interface EntityData {
  rows: RecordRow[]
  references: References
}

async function loadEntity(entity: Entity): Promise<EntityData> {
  const needed = referencedEntities(entity)
  const [rows, ...others] = await Promise.all([
    listRecords(entity.key),
    ...needed.map((key) => listRecords(key)),
  ])
  return {
    rows,
    references: Object.fromEntries(needed.map((key, index) => [key, others[index]])),
  }
}

export function RecordsPage() {
  const params = useRouteParams()
  const requested = params.get('type') as EntityKey
  const type = RECORD_TABS.includes(requested) ? requested : 'clients'
  const id = Number(params.get('id')) || null

  // Remounted per tab, so one tab never shows another tab's rows.
  return <EntityRecords key={type} entity={ENTITIES[type]} linkedId={id} />
}

function EntityRecords({ entity, linkedId }: { entity: Entity; linkedId: number | null }) {
  const load = useCallback(() => loadEntity(entity), [entity])
  const { data, loading, error, reload } = useApiData(load)
  const me = useApiData(getCurrentUser)
  const [search, setSearch] = useState('')
  // null: closed, 'new': adding, a record: editing it.
  const [editing, setEditing] = useState<RecordRow | 'new' | null>(null)
  const [saved, setSaved] = useState<string | null>(null)
  // The API enforces this too; the buttons are only hidden to avoid a dead end.
  const canEdit = Boolean(entity.editable) && me.data?.role === 'Admin'

  function open(target: RecordRow | 'new') {
    setSaved(null)
    setEditing(target)
  }

  const rows = useMemo(() => {
    if (!data) return null
    if (linkedId !== null) return data.rows.filter((row) => row.id === linkedId)
    // Newest first, so a record just added is at the top.
    return [...data.rows].sort((a, b) => b.id - a.id)
  }, [data, linkedId])

  return (
    <AppShell
      current="/records"
      actions={
        <>
          {canEdit && data && (
            <button
              type="button"
              onClick={() => open('new')}
              className="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
            >
              Add {entity.singular}
            </button>
          )}
          <RefreshButton onClick={reload} loading={loading} />
        </>
      }
    >
      <div className="space-y-4">
        <nav aria-label="Kinds of record" className="flex flex-wrap gap-2">
          {RECORD_TABS.map((key) => (
            <a
              key={key}
              href={`#/records?type=${key}`}
              aria-current={key === entity.key ? 'page' : undefined}
              className={`rounded-lg border px-3 py-1.5 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 ${
                key === entity.key
                  ? 'border-brand-600 bg-brand-600 text-white'
                  : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
              }`}
            >
              {ENTITIES[key].label}
            </a>
          ))}
        </nav>

        {linkedId !== null && (
          <p className="text-sm text-slate-600">
            Showing one {entity.singular}.{' '}
            <a className="font-medium text-brand-700 underline" href={`#/records?type=${entity.key}`}>
              Show all
            </a>
          </p>
        )}

        {saved && (
          <p role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
            {saved}
          </p>
        )}

        {editing && data && (
          <RecordForm
            key={editing === 'new' ? 'new' : editing.id}
            entity={entity}
            row={editing === 'new' ? null : editing}
            references={data.references}
            onCancel={() => setEditing(null)}
            onSaved={(row) => {
              // A new record is not the one the page was linked to: show them all.
              if (editing === 'new' && linkedId !== null) {
                window.location.hash = `/records?type=${entity.key}`
              }
              setEditing(null)
              setSaved(`Saved ${row[entity.nameField]}. The dashboard shows the change.`)
              reload()
            }}
          />
        )}

        <SectionCard
          title={entity.label}
          loading={loading}
          error={error}
          data={rows}
          onRetry={reload}
          emptyMessage={
            linkedId === null ? 'Nothing recorded yet.' : `This ${entity.singular} no longer exists.`
          }
        >
          {(items) => (
            <RecordTable
              entity={entity}
              rows={items}
              references={data?.references ?? {}}
              onEdit={canEdit ? open : undefined}
              search={linkedId === null ? { value: search, onChange: setSearch } : undefined}
            />
          )}
        </SectionCard>
      </div>
    </AppShell>
  )
}
