import { describe, expect, it } from 'vitest'
import {
  disambiguateLabel,
  formatAmount,
  formatCompact,
  formatCurrency,
  formatMoneyCompact,
  formatRate,
  isCurrencyUnit,
  formatNumber,
  formatRoi,
  formatStatus,
  stageLabel,
} from './format'

describe('formatCurrency', () => {
  it('formats a whole-dollar amount', () => {
    expect(formatCurrency(125000, 'USD')).toBe('$125,000')
  })

  it('formats zero', () => {
    expect(formatCurrency(0, 'USD')).toBe('$0')
  })
})

describe('formatAmount', () => {
  it('groups digits without assuming a currency', () => {
    expect(formatAmount(1800000)).toBe('1,800,000')
    expect(formatAmount(-1250.4)).toBe('-1,250')
  })
})

describe('formatCompact', () => {
  it('abbreviates large values for axes', () => {
    expect(formatCompact(1250000)).toBe('1.3M')
    expect(formatCompact(0)).toBe('0')
  })
})

describe('formatNumber', () => {
  it('adds thousands separators', () => {
    expect(formatNumber(1234567)).toBe('1,234,567')
  })
})

describe('formatRoi', () => {
  it('formats a positive percentage', () => {
    expect(formatRoi(50)).toBe('50.0%')
  })

  it('renders N/A for a null ROI (zero-budget campaign)', () => {
    expect(formatRoi(null)).toBe('N/A')
  })
})

describe('disambiguateLabel', () => {
  it('leaves a unique name untouched', () => {
    const entries = [
      { name: 'Acme Corp', id: 1 },
      { name: 'Nova Financial', id: 2 },
    ]
    expect(disambiguateLabel('Acme Corp', 1, entries)).toBe('Acme Corp')
  })

  it('appends the id when different records share a name', () => {
    const entries = [
      { name: 'Publicis Groupe', id: 2 },
      { name: 'Publicis Groupe', id: 6 },
      { name: 'Google', id: 3 },
    ]
    expect(disambiguateLabel('Publicis Groupe', 2, entries)).toBe(
      'Publicis Groupe (#2)',
    )
    expect(disambiguateLabel('Publicis Groupe', 6, entries)).toBe(
      'Publicis Groupe (#6)',
    )
  })

  it('keeps the plain name when one record appears in several rows', () => {
    const entries = [
      { name: 'Epsilon', id: 738 },
      { name: 'Epsilon', id: 738 },
      { name: 'Epsilon', id: 738 },
    ]
    expect(disambiguateLabel('Epsilon', 738, entries)).toBe('Epsilon')
  })
})

describe('formatStatus', () => {
  it('turns status codes into readable words', () => {
    expect(formatStatus('on_hold')).toBe('On hold')
    expect(formatStatus('completed')).toBe('Completed')
    expect(formatStatus('in-progress')).toBe('In progress')
  })
})

describe('stageLabel', () => {
  it('uses everyday words for stages and falls back to readable codes', () => {
    expect(stageLabel('planned')).toBe('Not started')
    expect(stageLabel('active')).toBe('Running')
    expect(stageLabel('completed')).toBe('Finished')
    expect(stageLabel('under_review')).toBe('Under review')
  })
})

describe('short number formats', () => {
  it('never shows a trailing .0, on any ICU version', () => {
    expect(formatMoneyCompact(178000, 'USD')).toBe('$178K')
    expect(formatMoneyCompact(177602, 'USD')).toBe('$177.6K')
    expect(formatMoneyCompact(47100000, 'USD')).toBe('$47.1M')
    expect(formatCompact(178000)).toBe('178K')
  })
})

describe('currencies', () => {
  it('shows the symbol of the stored currency', () => {
    expect(formatCurrency(125000, 'EUR')).toBe('€125,000')
    expect(formatMoneyCompact(1_250_000, 'GBP')).toBe('£1.3M')
    expect(formatRate(1.468, 'USD')).toBe('$1.47')
  })

  it('tells currency units from other KPI units', () => {
    expect(isCurrencyUnit('EUR')).toBe(true)
    expect(isCurrencyUnit('%')).toBe(false)
    expect(isCurrencyUnit('count')).toBe(false)
  })
})
