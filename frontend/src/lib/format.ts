export function formatNumber(value: number): string {
  return new Intl.NumberFormat('en-US').format(value)
}

/**
 * Monetary amounts (budgets, revenue, salaries) are stored without a
 * currency in the schema, and the source data mixes origins, so they
 * are shown as plain grouped numbers rather than with an assumed
 * currency symbol. KPI values carry their own `unit` and use that.
 */
export function formatAmount(value: number): string {
  return new Intl.NumberFormat('en-US', {
    maximumFractionDigits: 0,
  }).format(value)
}

/** Compact axis labels: 1,250,000 -> 1.3M. */
export function formatCompact(value: number): string {
  return new Intl.NumberFormat('en-US', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(value)
}

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(value)
}

export function formatRoi(value: number | null): string {
  return value === null ? 'N/A' : `${value.toFixed(1)}%`
}

/**
 * The `companies` table has 4 rows literally named "Publicis Groupe".
 * Any UI element that lists companies by name must disambiguate them
 * with the id, or distinct companies would look like one merged bar.
 */
export function disambiguateLabel(
  name: string,
  id: number,
  allNames: string[],
): string {
  const isDuplicate =
    allNames.filter((candidate) => candidate === name).length > 1

  return isDuplicate ? `${name} (#${id})` : name
}
