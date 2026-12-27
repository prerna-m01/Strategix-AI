export function formatNumber(value: number): string {
  return new Intl.NumberFormat('en-US').format(value)
}

/** Plain grouped numbers (counts and other non-money values). */
export function formatAmount(value: number): string {
  return new Intl.NumberFormat('en-US', {
    maximumFractionDigits: 0,
  }).format(value)
}

/** Compact axis labels: 1,250,000 -> 1.3M. */
export function formatCompact(value: number): string {
  return new Intl.NumberFormat('en-US', {
    notation: 'compact',
    // Explicit minimum: older ICU data (e.g. Node 22) otherwise renders
    // 178000 as "178.0K" instead of "178K".
    minimumFractionDigits: 0,
    maximumFractionDigits: 1,
  }).format(value)
}

/** Short amounts for cards and axes: 1,250,000 USD -> $1.3M. */
export function formatMoneyCompact(value: number, currency: string): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    notation: 'compact',
    minimumFractionDigits: 0,
    maximumFractionDigits: 1,
  }).format(value)
}

/** Amounts in full: 1250000 USD -> $1,250,000. */
export function formatCurrency(value: number, currency: string): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value)
}

/** Small amounts with cents, for "return per $1 spent": 1.47 USD -> $1.47. */
export function formatRate(value: number, currency: string): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value)
}

/** Whether a KPI unit is a currency code (USD, EUR) rather than %, count, ... */
export function isCurrencyUnit(unit: string): boolean {
  return /^[A-Z]{3}$/.test(unit)
}

const STAGE_LABELS: Record<string, string> = {
  planned: 'Not started',
  active: 'Running',
  paused: 'Paused',
  on_hold: 'On hold',
  completed: 'Finished',
  inactive: 'Ended',
}

/** Stage of a project or campaign in everyday words: "completed" -> "Finished". */
export function stageLabel(status: string): string {
  return STAGE_LABELS[status] ?? formatStatus(status)
}

/** Database status codes as words: "on_hold" -> "On hold". */
export function formatStatus(status: string): string {
  const words = status.replace(/[_-]+/g, ' ').trim().toLowerCase()
  return words ? words[0].toUpperCase() + words.slice(1) : status
}

export function formatRoi(value: number | null): string {
  return value === null ? 'N/A' : `${value.toFixed(1)}%`
}

/**
 * Names are not unique in the schema (two companies, or departments in
 * different companies, can share a name). Any UI element that lists
 * records by name must disambiguate them with the id, or distinct
 * records would look like one merged bar or line.
 */
export function disambiguateLabel(
  name: string,
  id: number,
  allEntries: { name: string; id: number }[],
): string {
  // Ambiguous only when the same name belongs to different records; the
  // same record appearing in several rows (e.g. one department with
  // several KPIs) keeps its plain name.
  const idsWithName = new Set(
    allEntries.filter((entry) => entry.name === name).map((entry) => entry.id),
  )

  return idsWithName.size > 1 ? `${name} (#${id})` : name
}
