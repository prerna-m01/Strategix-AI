import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { ME, mockApi } from './test/mockApi'

const NOT_SIGNED_IN = () => ({ status: 401, body: { detail: 'Not authenticated' } })

/**
 * The backend's session cookie, simulated: /auth/me answers 401 until
 * /auth/login succeeds, then returns the user.
 */
function sessionRoutes(extra: Record<string, unknown> = {}) {
  let signedIn = false
  return {
    '/auth/login': () => {
      signedIn = true
      return { body: { access_token: 'not-stored-by-the-app', token_type: 'bearer' } }
    },
    '/auth/me': () => (signedIn ? { body: ME } : NOT_SIGNED_IN()),
    '/auth/logout': () => {
      signedIn = false
      return { status: 204, body: null }
    },
    ...extra,
  }
}

describe('App routing and protection', () => {
  beforeEach(() => {
    localStorage.clear()
    window.location.hash = ''
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('shows the sign-in page for any route when there is no session', async () => {
    mockApi({ '/auth/me': NOT_SIGNED_IN })
    window.location.hash = '#/decision'

    render(<App />)

    expect(
      await screen.findByRole('heading', { name: /sign in to insights/i }),
    ).toBeInTheDocument()
    expect(screen.queryByRole('navigation', { name: 'Sections' })).not.toBeInTheDocument()
  })

  it('opens straight on the dashboard when the session cookie is still valid', async () => {
    mockApi({ '/auth/me': ME })

    render(<App />)

    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument()
  })

  it('signs in against the API and lands on the dashboard with section links', async () => {
    const fetchMock = mockApi(sessionRoutes())

    render(<App />)
    fireEvent.change(await screen.findByLabelText('Email'), {
      target: { value: 'dev@strategix.local' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'pw' },
    })
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument()
    expect(await screen.findByText('Dev User')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/auth/login'),
      expect.objectContaining({ method: 'POST' }),
    )
    // The token in the login response is never kept by the browser app.
    expect(localStorage.length).toBe(0)
    // The sidebar lists the dashboard's sections as jump links.
    for (const label of ['Summary', 'Campaigns', 'Yearly results', 'People', 'Clients & projects']) {
      expect(screen.getAllByRole('button', { name: label }).length).toBeGreaterThan(0)
    }
    // Every other page has a link in the menu.
    for (const [name, href] of [
      [/ask a question/i, '#/knowledge'],
      [/get a recommendation/i, '#/decision'],
      [/revenue forecast/i, '#/prediction'],
      [/overview/i, '#/overview'],
      [/system health/i, '#/system'],
    ] as const) {
      expect(screen.getByRole('link', { name })).toHaveAttribute('href', href)
    }
    // Empty database: the dashboard says so instead of showing fake values.
    expect(await screen.findByText('No business data yet')).toBeInTheDocument()
  })

  it('returns to the sign-in page when the session expires', async () => {
    mockApi({
      '/auth/me': ME,
      '/analytics/headcount-by-department': () => ({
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
    const fetchMock = mockApi(sessionRoutes({ '/auth/me': ME }))

    render(<App />)
    fireEvent.click(await screen.findByRole('button', { name: 'Sign out' }))

    expect(await screen.findByText('You have been signed out.')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/auth/logout'),
      expect.objectContaining({ method: 'POST' }),
    )
  })
})
