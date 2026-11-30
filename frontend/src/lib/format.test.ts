import { describe, expect, it } from 'vitest'
import {
  disambiguateLabel,
  formatAmount,
  formatCompact,
  formatCurrency,
  formatNumber,
  formatRoi,
} from './format'

describe('formatCurrency', () => {
  it('formats a whole-dollar amount', () => {
    expect(formatCurrency(125000)).toBe('$125,000')
  })

  it('formats zero', () => {
    expect(formatCurrency(0)).toBe('$0')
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
    const names = ['Acme Corp', 'Nova Financial']
    expect(disambiguateLabel('Acme Corp', 1, names)).toBe('Acme Corp')
  })

  it('appends the id when the same name appears more than once', () => {
    const names = ['Publicis Groupe', 'Publicis Groupe', 'Google']
    expect(disambiguateLabel('Publicis Groupe', 2, names)).toBe(
      'Publicis Groupe (#2)',
    )
    expect(disambiguateLabel('Publicis Groupe', 6, names)).toBe(
      'Publicis Groupe (#6)',
    )
  })
})
