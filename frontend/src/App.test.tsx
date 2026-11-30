import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { ME, mockApi } from './test/mockApi'

function makeToken(exp: number) {
  const encode = (value: object) =>
    btoa(JSON.stringify(value)).replace(/=+$/, '')
  return `${encode({ alg: 'HS256' })}.${encode({ sub: 'x', exp })}.sig`
}

const FAR_FUTURE = 4102444800 // 2100-01-01

describe('App routing and protection', () => {
  beforeEach(() => {
    localStorage.clear()
    window.location.hash = ''
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('shows the sign-in page for any route when signed out', () => {
    mockApi({})
    window.location.hash = '#/decision'

    render(<App />)

    expect(
      screen.getByRole('heading', { name: /sign in to strategix ai/i }),
    ).toBeInTheDocument()
    expect(
      screen.queryByRole('navigation', { name: 'Main' }),
    ).not.toBeInTheDocument()
  })

  it('drops an expired stored token and explains why', () => {
    mockApi({})
    localStorage.setItem('strategix_ai_token', makeToken(1))

    render(<App />)

    expect(
      screen.getByText('Your session has expired. Please sign in again.'),
    ).toBeInTheDocument()
    expect(localStorage.getItem('strategix_ai_token')).toBeNull()
  })

  it('signs in against the API and lands on the overview with navigation', async () => {
    const fetchMock = mockApi({
      '/auth/login': {
        access_token: makeToken(FAR_FUTURE),
        token_type: 'bearer',
      },
      '/auth/me': ME,
    })

    render(<App />)
    fireEvent.change(screen.getByLabelText('Email'), {
      target: { value: 'dev@strategix.local' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'pw' },
    })
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    expect(
      await screen.findByRole('heading', { name: 'Executive Overview' }),
    ).toBeInTheDocument()
    expect(
      await screen.findByText('Dev User'),
    ).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/auth/login'),
      expect.objectContaining({ method: 'POST' }),
    )
    for (const label of [
      'Executive Overview',
      'Business Analytics',
      'Knowledge Assistant',
      'Decision Assistant',
      'Revenue Prediction',
      'System & Data Status',
    ]) {
      expect(screen.getAllByRole('link', { name: label }).length).toBeGreaterThan(0)
    }
    // Empty database: the overview says so instead of showing fake values.
    expect(
      await screen.findByText('Little business data is loaded'),
    ).toBeInTheDocument()
  })

  it('returns to the sign-in page when the API rejects the token', async () => {
    localStorage.setItem('strategix_ai_token', makeToken(FAR_FUTURE))
    mockApi({
      '/auth/me': () => ({
        status: 401,
        body: { detail: 'Invalid or expired token' },
      }),
    })

    render(<App />)

    await waitFor(() =>
      expect(
        screen.getByText('Your session has expired. Please sign in again.'),
      ).toBeInTheDocument(),
    )
  })

  it('signs out from the header', async () => {
    localStorage.setItem('strategix_ai_token', makeToken(FAR_FUTURE))
    mockApi({ '/auth/me': ME })

    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Sign out' }))

    expect(screen.getByText('You have been signed out.')).toBeInTheDocument()
    expect(localStorage.getItem('strategix_ai_token')).toBeNull()
  })
})
