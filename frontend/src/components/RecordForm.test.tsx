import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App'
import { ME, mockApi } from '../test/mockApi'

const CAMPAIGN = {
  id: 7,
  campaign_id: 'CMP7',
  project_id: 1,
  campaign_name: 'Spring launch',
  campaign_type: 'Email',
  status: 'completed',
  start_date: '2025-01-01',
  end_date: null,
  budget: '1000.00',
  revenue_generated: '400.00',
  currency: 'EUR',
}

function sentBody(fetchMock: ReturnType<typeof mockApi>, method: string) {
  const call = fetchMock.mock.calls.find(([, init]) => init?.method === method)!
  return { url: call[0], body: JSON.parse(String(call[1]!.body)) }
}

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })

describe('data management', () => {
  beforeEach(() => {
    window.location.hash = '#/records?type=campaigns'
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('edits a record and reloads the list', async () => {
    let stored: Record<string, unknown> = CAMPAIGN
    const fetchMock = mockApi({
      '/auth/me': ME,
      '/campaigns/': () => ({ body: [stored] }),
      '/projects/': [{ id: 1, project_name: 'Rebrand' }],
      '/campaigns/7': (init?: RequestInit) => {
        stored = { ...CAMPAIGN, ...JSON.parse(String(init!.body)) }
        return { body: stored }
      },
    })
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: 'Edit Spring launch' }))
    expect(screen.getByLabelText('Code')).toHaveAttribute('readonly')
    type('Budget', '2500.50')
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByText(/Saved Spring launch/)).toBeInTheDocument()
    expect(await screen.findByRole('cell', { name: '€2,501' })).toBeInTheDocument()
    const { url, body } = sentBody(fetchMock, 'PUT')
    expect(url).toContain('/campaigns/7')
    expect(body).toMatchObject({ budget: '2500.50', project_id: 1, end_date: null, currency: 'EUR' })
  })

  it('adds a record with defaults', async () => {
    const fetchMock = mockApi({
      '/auth/me': ME,
      '/campaigns/': (init?: RequestInit) =>
        init?.method === 'POST' ? { body: { ...CAMPAIGN, id: 8 } } : { body: [] },
      '/projects/': [{ id: 1, project_name: 'Rebrand' }],
    })
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: 'Add campaign' }))
    type('Code', 'CMP8')
    type('Campaign', 'Autumn')
    fireEvent.submit(screen.getByRole('button', { name: 'Save' }).closest('form')!)

    await screen.findByText(/^Saved/)
    expect(sentBody(fetchMock, 'POST').body).toMatchObject({
      campaign_id: 'CMP8',
      project_id: 1,
      currency: 'USD',
      status: 'planned',
    })
  })

  it('shows API validation errors beside their fields and keeps the input', async () => {
    mockApi({
      '/auth/me': ME,
      '/campaigns/': [CAMPAIGN],
      '/projects/': [{ id: 1, project_name: 'Rebrand' }],
      '/campaigns/7': () => ({
        status: 422,
        body: {
          detail: [
            { loc: ['body', 'budget'], msg: 'Input should be greater than or equal to 0' },
            { loc: ['body', 'currency'], msg: 'Value error, Unknown currency code' },
          ],
        },
      }),
    })
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: 'Edit Spring launch' }))
    type('Budget', '-5')
    fireEvent.submit(screen.getByRole('button', { name: 'Save' }).closest('form')!)

    expect(await screen.findByText('Input should be greater than or equal to 0')).toBeInTheDocument()
    expect(screen.getByText('Unknown currency code')).toBeInTheDocument()
    expect(screen.getByLabelText('Budget')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByLabelText('Budget')).toHaveValue(-5)
  })

  it('shows errors about the whole record above the buttons', async () => {
    mockApi({
      '/auth/me': ME,
      '/campaigns/': (init?: RequestInit) =>
        init?.method === 'POST'
          ? { status: 409, body: { detail: 'Campaign code already exists' } }
          : { body: [CAMPAIGN] },
    })
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: 'Add campaign' }))
    fireEvent.submit(screen.getByRole('button', { name: 'Save' }).closest('form')!)
    expect(await screen.findByText('Not saved: Campaign code already exists')).toBeInTheDocument()
  })

  it('offers no editing to anyone but an admin, or for departments', async () => {
    mockApi({ '/auth/me': { ...ME, role: 'Viewer' }, '/campaigns/': [CAMPAIGN] })
    const { unmount } = render(<App />)
    await screen.findByRole('cell', { name: 'Spring launch' })
    expect(screen.queryByRole('button', { name: /Edit|Add/ })).not.toBeInTheDocument()
    unmount()

    window.location.hash = '#/records?type=departments'
    mockApi({ '/auth/me': ME, '/departments/': [{ id: 1, name: 'Sales', description: null, company_id: 1 }] })
    render(<App />)
    await screen.findByRole('cell', { name: 'Sales' })
    await waitFor(() => expect(screen.getByText('Dev User')).toBeInTheDocument())
    expect(screen.queryByRole('button', { name: /Edit|Add/ })).not.toBeInTheDocument()
  })
})
