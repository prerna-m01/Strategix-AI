import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ApiError } from '../api/client'
import { saveRecord } from '../api/records'
import { useAuth } from '../context/authState'
import { stageLabel } from '../lib/format'
import {
  formValues,
  referenceChoices,
  toPayload,
  type Entity,
  type Field,
  type RecordRow,
  type References,
} from '../lib/records'

const INPUT_TYPES: Partial<Record<Field['kind'], string>> = {
  date: 'date',
  number: 'number',
  money: 'number',
}

/**
 * Add or edit one record. The API decides what is valid: its messages
 * appear beside the field they are about, or above the buttons when they
 * concern the whole record.
 */
export function RecordForm({
  entity,
  row,
  references,
  onSaved,
  onCancel,
}: {
  entity: Entity
  row: RecordRow | null
  references: References
  onSaved: (row: RecordRow) => void
  onCancel: () => void
}) {
  const { expireSession } = useAuth()
  const [values, setValues] = useState(() => formValues(entity, row, references))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<ApiError | null>(null)
  const heading = useRef<HTMLHeadingElement>(null)

  // The form opens above the list, possibly out of view.
  useEffect(() => heading.current?.focus(), [])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      onSaved(await saveRecord(entity.key, row?.id ?? null, toPayload(entity, values)))
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        expireSession()
        return
      }
      setError(caught instanceof ApiError ? caught : new ApiError(0, 'The record could not be saved.'))
      setSaving(false)
    }
  }

  const known = entity.fields.some((field) => error?.fields[field.name])

  return (
    <section
      aria-labelledby="record-form-heading"
      className="rounded-xl border border-brand-200 bg-white p-5 shadow-sm"
    >
      <h2
        id="record-form-heading"
        ref={heading}
        tabIndex={-1}
        className="mb-4 text-sm font-semibold text-slate-800 outline-none"
      >
        {row ? `Edit ${row[entity.nameField]}` : `Add ${entity.singular}`}
      </h2>
      <form onSubmit={(event) => void handleSubmit(event)} className="space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {entity.fields.map((field) => (
            <FieldInput
              key={field.name}
              field={field}
              value={values[field.name]}
              readOnly={Boolean(field.fixed && row)}
              error={error?.fields[field.name]}
              references={references}
              onChange={(value) => setValues((current) => ({ ...current, [field.name]: value }))}
            />
          ))}
        </div>
        {error && (
          <p role="alert" className="text-sm text-red-700">
            {known ? 'Not saved. Check the marked fields.' : `Not saved: ${error.message}`}
          </p>
        )}
        <div className="flex gap-3">
          <button
            type="submit"
            disabled={saving}
            className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
          >
            {saving ? 'Saving…' : 'Save'}
          </button>
          <button
            type="button"
            onClick={onCancel}
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
          >
            Cancel
          </button>
        </div>
      </form>
    </section>
  )
}

function FieldInput({
  field,
  value,
  readOnly,
  error,
  references,
  onChange,
}: {
  field: Field
  value: string
  readOnly: boolean
  error?: string
  references: References
  onChange: (value: string) => void
}) {
  const id = `record-${field.name}`
  const common = {
    id,
    value,
    required: !field.optional,
    'aria-invalid': error ? true : undefined,
    'aria-describedby': error ? `${id}-error` : undefined,
    className: `w-full rounded-md border bg-white px-2.5 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100 read-only:bg-slate-50 read-only:text-slate-500 ${
      error ? 'border-red-400' : 'border-slate-300'
    }`,
  }

  return (
    <div className="min-w-0">
      <label htmlFor={id} className="mb-1 block text-xs font-medium text-slate-600">
        {field.label}
        {field.optional && <span className="font-normal text-slate-400"> (optional)</span>}
      </label>
      {field.kind === 'status' || field.kind === 'reference' ? (
        <select {...common} onChange={(event) => onChange(event.target.value)}>
          {field.kind === 'reference' && <option value="">Choose…</option>}
          {choices(field, value, references).map((choice) => (
            <option key={choice.value} value={choice.value}>
              {choice.label}
            </option>
          ))}
        </select>
      ) : (
        <input
          {...common}
          type={INPUT_TYPES[field.kind] ?? 'text'}
          step={INPUT_TYPES[field.kind] === 'number' ? 'any' : undefined}
          maxLength={field.kind === 'currency' ? 3 : undefined}
          readOnly={readOnly}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
      {error && (
        <p id={`${id}-error`} className="mt-1 text-xs text-red-700">
          {error}
        </p>
      )}
    </div>
  )
}

function choices(field: Field, value: string, references: References) {
  if (field.kind === 'reference') return referenceChoices(field, references)
  // Keep a stored status that is not one of the usual ones.
  const options = field.options!.includes(value) ? field.options! : [value, ...field.options!]
  return options.map((option) => ({ value: option, label: stageLabel(option) }))
}
