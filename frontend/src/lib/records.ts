import { formatCurrency, formatNumber, stageLabel } from './format'

/** A record as the API returns it. */
export type RecordRow = { id: number } & Record<string, string | number | null>

export type EntityKey = 'clients' | 'projects' | 'campaigns' | 'kpis' | 'departments' | 'companies'

export interface Field {
  name: string
  label: string
  kind: 'text' | 'number' | 'money' | 'currency' | 'date' | 'status' | 'reference'
  /** For references: which records this field points to. */
  entity?: EntityKey
  /** For statuses: the choices offered. */
  options?: string[]
  optional?: boolean
  /** Left out of the list to keep it readable. */
  hidden?: boolean
}

export interface Entity {
  key: EntityKey
  label: string
  /** One record in a sentence: "Add client". */
  singular: string
  path: string
  /** The field that names a record in lists and choices. */
  nameField: string
  fields: Field[]
}

const STAGES = ['planned', 'active', 'paused', 'on_hold', 'completed']
const CURRENCY: Field = { name: 'currency', label: 'Currency', kind: 'currency', hidden: true }
const COMPANY: Field = {
  name: 'company_id',
  label: 'Company',
  kind: 'reference',
  entity: 'companies',
  hidden: true,
}

/** One description per kind of record, used for its list and its form. */
export const ENTITIES: Record<EntityKey, Entity> = {
  clients: {
    key: 'clients',
    label: 'Clients',
    singular: 'client',
    path: '/clients/',
    nameField: 'client_name',
    fields: [
      { name: 'client_id', label: 'Code', kind: 'text' },
      { name: 'client_name', label: 'Client', kind: 'text' },
      { name: 'industry', label: 'Industry', kind: 'text' },
      { name: 'location', label: 'Location', kind: 'text', hidden: true },
      { name: 'contact_person', label: 'Contact person', kind: 'text' },
      { name: 'email', label: 'Email', kind: 'text', hidden: true },
      COMPANY,
      { name: 'annual_contract_value', label: 'Contract value per year', kind: 'money' },
      CURRENCY,
      { name: 'contract_start_date', label: 'Contract start', kind: 'date', hidden: true },
      { name: 'contract_end_date', label: 'Contract end', kind: 'date', optional: true },
      { name: 'status', label: 'Status', kind: 'status', options: ['active', 'inactive'] },
    ],
  },
  projects: {
    key: 'projects',
    label: 'Projects',
    singular: 'project',
    path: '/projects/',
    nameField: 'project_name',
    fields: [
      { name: 'project_id', label: 'Code', kind: 'text' },
      { name: 'project_name', label: 'Project', kind: 'text' },
      { name: 'client_id', label: 'Client', kind: 'reference', entity: 'clients' },
      COMPANY,
      { name: 'project_type', label: 'Type of project', kind: 'text' },
      { name: 'description', label: 'Description', kind: 'text', optional: true, hidden: true },
      { name: 'budget', label: 'Budget', kind: 'money' },
      CURRENCY,
      { name: 'start_date', label: 'Start', kind: 'date' },
      { name: 'end_date', label: 'End', kind: 'date', optional: true },
      { name: 'status', label: 'Status', kind: 'status', options: STAGES },
    ],
  },
  campaigns: {
    key: 'campaigns',
    label: 'Campaigns',
    singular: 'campaign',
    path: '/campaigns/',
    nameField: 'campaign_name',
    fields: [
      { name: 'campaign_id', label: 'Code', kind: 'text' },
      { name: 'campaign_name', label: 'Campaign', kind: 'text' },
      { name: 'project_id', label: 'Project', kind: 'reference', entity: 'projects', hidden: true },
      { name: 'campaign_type', label: 'Channel', kind: 'text' },
      { name: 'budget', label: 'Budget', kind: 'money' },
      { name: 'revenue_generated', label: 'Revenue', kind: 'money' },
      CURRENCY,
      { name: 'start_date', label: 'Start', kind: 'date' },
      { name: 'end_date', label: 'End', kind: 'date', optional: true },
      { name: 'status', label: 'Status', kind: 'status', options: STAGES },
    ],
  },
  kpis: {
    key: 'kpis',
    label: 'Yearly results (KPIs)',
    singular: 'yearly result',
    path: '/business-kpis/',
    nameField: 'metric_name',
    fields: [
      { name: 'metric_name', label: 'Measure', kind: 'text' },
      { name: 'department_id', label: 'Department', kind: 'reference', entity: 'departments' },
      { name: 'year', label: 'Year', kind: 'number' },
      { name: 'metric_value', label: 'Value', kind: 'number' },
      { name: 'unit', label: 'Unit', kind: 'text' },
    ],
  },
  departments: {
    key: 'departments',
    label: 'Departments',
    singular: 'department',
    path: '/departments/',
    nameField: 'name',
    fields: [
      { name: 'name', label: 'Department', kind: 'text' },
      { name: 'description', label: 'Description', kind: 'text' },
      { ...COMPANY, hidden: false },
    ],
  },
  companies: {
    key: 'companies',
    label: 'Companies',
    singular: 'company',
    path: '/companies/',
    nameField: 'name',
    fields: [{ name: 'name', label: 'Company', kind: 'text' }],
  },
}

/** The tabs of the Company records page. */
export const RECORD_TABS: EntityKey[] = ['clients', 'projects', 'campaigns', 'kpis', 'departments']

/** Records of other kinds needed to show names instead of ids. */
export function referencedEntities(entity: Entity): EntityKey[] {
  return [...new Set(entity.fields.flatMap((field) => (field.entity ? [field.entity] : [])))]
}

export type References = Partial<Record<EntityKey, RecordRow[]>>

/** A stored value as people read it. */
export function displayValue(field: Field, row: RecordRow, references: References): string {
  const value = row[field.name]
  if (value === null || value === undefined || value === '') return '—'

  switch (field.kind) {
    case 'money':
      return formatCurrency(Number(value), String(row.currency))
    case 'number':
      // Years are not grouped: 2025, not 2,025.
      return field.name === 'year' ? String(value) : formatNumber(Number(value))
    case 'status':
      return stageLabel(String(value))
    case 'reference': {
      const match = references[field.entity!]?.find((candidate) => candidate.id === value)
      return match ? String(match[ENTITIES[field.entity!].nameField]) : `#${value}`
    }
    default:
      return String(value)
  }
}
