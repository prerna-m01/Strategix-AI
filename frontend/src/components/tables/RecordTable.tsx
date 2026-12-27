import { useState } from 'react'
import { displayValue, type Entity, type RecordRow, type References } from '../../lib/records'

const PAGE_SIZE = 25

/** Any kind of record as a table, with the columns its Entity describes. */
export function RecordTable({
  entity,
  rows,
  references,
  search,
  onEdit,
}: {
  entity: Entity
  rows: RecordRow[]
  references: References
  search?: { value: string; onChange: (value: string) => void }
  onEdit?: (row: RecordRow) => void
}) {
  const [limit, setLimit] = useState(PAGE_SIZE)
  const columns = entity.fields.filter((field) => !field.hidden)
  const query = search?.value.trim().toLowerCase() ?? ''
  // Searches every field, including those not shown as a column.
  const matches = query
    ? rows.filter((row) =>
        entity.fields.some((field) =>
          displayValue(field, row, references).toLowerCase().includes(query),
        ),
      )
    : rows
  const visible = matches.slice(0, limit)

  return (
    <div>
      {search && (
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <input
            type="search"
            aria-label={`Search ${entity.label}`}
            placeholder="Search"
            value={search.value}
            onChange={(event) => {
              search.onChange(event.target.value)
              setLimit(PAGE_SIZE)
            }}
            className="w-full max-w-xs rounded-md border border-slate-300 px-2.5 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
          />
          <p role="status" className="text-xs text-slate-500">
            Showing {visible.length} of {matches.length}
          </p>
        </div>
      )}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-slate-500">
              {columns.map((field) => (
                <th
                  key={field.name}
                  className={`py-2 pr-4 font-medium ${isNumeric(field.kind) ? 'text-right' : ''}`}
                >
                  {field.label}
                </th>
              ))}
              {onEdit && (
                <th className="py-2 font-medium">
                  <span className="sr-only">Actions</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {visible.map((row) => (
              <tr key={row.id} className="border-b border-slate-100 last:border-0">
                {columns.map((field) => (
                  <td
                    key={field.name}
                    className={`py-2 pr-4 ${isNumeric(field.kind) ? 'text-right tabular-nums' : ''} ${
                      field.kind === 'date' ? 'whitespace-nowrap' : ''
                    } ${
                      field.name === entity.nameField ? 'font-medium text-slate-800' : 'text-slate-600'
                    }`}
                  >
                    {displayValue(field, row, references)}
                  </td>
                ))}
                {onEdit && (
                  <td className="py-2 text-right">
                    <button
                      type="button"
                      aria-label={`Edit ${row[entity.nameField]}`}
                      onClick={() => onEdit(row)}
                      className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
                    >
                      Edit
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {matches.length > limit && (
        <button
          type="button"
          onClick={() => setLimit((value) => value + PAGE_SIZE)}
          className="mt-3 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
        >
          Show more
        </button>
      )}
    </div>
  )
}

const isNumeric = (kind: string) => kind === 'number' || kind === 'money'
