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

const ALERT = {
  rule: 'negative_roi',
  rule_title: 'Finished campaigns that lost money',
  kind: 'risk',
  severity: 'high',
  title: 'Spring launch',
  detail: 'Earned 400 EUR on a budget of 1,000 EUR (ROI -60.0%).',
  entity: 'campaigns',
  entity_id: 7,
}

const ROUTES = {
  '/auth/me': ME,
  '/campaigns/': [CAMPAIGN, { ...CAMPAIGN, id: 8, campaign_id: 'CMP8', campaign_name: 'Autumn launch' }],
  '/projects/': [{ id: 1, project_name: 'Rebrand' }],
}

describe('alerts and records', () => {
  beforeEach(() => {
    window.location.hash = ''
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('links each alert on the overview to its record', async () => {
    mockApi({ ...ROUTES, '/analytics/alerts': [ALERT] })
    window.location.hash = '#/overview'
    render(<App />)

    const link = await screen.findByRole('link', { name: /Spring launch/ })
    expect(link).toHaveAttribute('href', '#/records?type=campaigns&id=7')
    expect(screen.getByText('Finished campaigns that lost money (1)')).toBeInTheDocument()
  })

  it('shows long alert groups shortened, with a way to see them all', async () => {
    const many = [1, 2, 3, 4].map((id) => ({ ...ALERT, title: `Loss ${id}`, entity_id: id }))
    mockApi({ ...ROUTES, '/analytics/alerts': many })
    window.location.hash = '#/overview'
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: 'Show all 4' }))
    expect(screen.getByRole('link', { name: /Loss 4/ })).toBeInTheDocument()
  })

  it('exports the report from the overview in one click', async () => {
    const createObjectURL = vi.fn((_file: Blob) => 'blob:report')
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL, revokeObjectURL: vi.fn() }))
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    mockApi({ ...ROUTES, '/analytics/executive-report': '# Executive report' })
    window.location.hash = '#/overview'
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: 'Export report' }))
    await waitFor(() => expect(click).toHaveBeenCalled())
    expect(await createObjectURL.mock.calls[0][0].text()).toBe('# Executive report')
    click.mockRestore()
  })

  it('says so when the report cannot be exported', async () => {
    mockApi({
      ...ROUTES,
      '/analytics/executive-report': () => ({ status: 503, body: { detail: 'Try later.' } }),
    })
    window.location.hash = '#/overview'
    render(<App />)

    fireEvent.click(await screen.findByRole('button', { name: 'Export report' }))
    expect(await screen.findByText('Report not saved: Try later.')).toBeInTheDocument()
  })

  it('opens the linked record on its own, in its own currency', async () => {
    mockApi(ROUTES)
    window.location.hash = '#/records?type=campaigns&id=7'
    render(<App />)

    expect(await screen.findByRole('cell', { name: 'Spring launch' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '€1,000' })).toBeInTheDocument()
    expect(screen.queryByText('Autumn launch')).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Show all' })).toHaveAttribute(
      'href',
      '#/records?type=campaigns',
    )
  })

  it('searches the list, also by fields that are not columns', async () => {
    mockApi(ROUTES)
    window.location.hash = '#/records?type=campaigns'
    render(<App />)

    const search = await screen.findByRole('searchbox', { name: 'Search Campaigns' })
    fireEvent.change(search, { target: { value: 'rebrand' } })
    expect(screen.getAllByText(/launch/)).toHaveLength(2)
    fireEvent.change(search, { target: { value: 'autumn' } })
    expect(screen.queryByText('Spring launch')).not.toBeInTheDocument()
  })
})
