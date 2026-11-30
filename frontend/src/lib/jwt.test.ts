import { describe, expect, it } from 'vitest'
import { getTokenExpiry, isTokenExpired } from './jwt'

function makeToken(payload: object): string {
  const encode = (value: object) =>
    btoa(JSON.stringify(value)).replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_')

  return `${encode({ alg: 'HS256' })}.${encode(payload)}.signature`
}

describe('getTokenExpiry', () => {
  it('reads the exp claim in milliseconds', () => {
    expect(getTokenExpiry(makeToken({ exp: 1700000000 }))).toBe(1700000000000)
  })

  it('returns null for non-JWT strings and tokens without exp', () => {
    expect(getTokenExpiry('valid-token')).toBeNull()
    expect(getTokenExpiry(makeToken({ sub: 'x' }))).toBeNull()
    expect(getTokenExpiry('a.!!!.c')).toBeNull()
  })
})

describe('isTokenExpired', () => {
  it('compares exp with the current time', () => {
    const token = makeToken({ exp: 1000 })
    expect(isTokenExpired(token, 999_000)).toBe(false)
    expect(isTokenExpired(token, 1_000_000)).toBe(true)
  })

  it('treats tokens without a readable expiry as not expired', () => {
    expect(isTokenExpired('valid-token')).toBe(false)
  })
})
