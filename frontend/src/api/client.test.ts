import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, NETWORK_ERROR_STATUS, apiFetch, apiPost } from './client'

describe('apiFetch', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('sends the bearer token and returns parsed JSON on success', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [{ department_id: 1, employee_count: 3 }],
    })
    vi.stubGlobal('fetch', fetchMock)

    const result = await apiFetch('/analytics/headcount-by-department', 'abc')

    expect(result).toEqual([{ department_id: 1, employee_count: 3 }])
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/analytics/headcount-by-department'),
      expect.objectContaining({ headers: { Authorization: 'Bearer abc' } }),
    )
  })

  it('sends no Authorization header when there is no token', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [],
    })
    vi.stubGlobal('fetch', fetchMock)

    await apiFetch('/analytics/headcount-by-department', null)

    expect(fetchMock).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({ headers: {} }),
    )
  })

  it('throws an ApiError with status 401 on an unauthorized response', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 401,
      statusText: 'Unauthorized',
      json: async () => ({ detail: 'Invalid or expired token' }),
    })
    vi.stubGlobal('fetch', fetchMock)

    await expect(
      apiFetch('/analytics/headcount-by-department', 'expired-token'),
    ).rejects.toMatchObject({
      status: 401,
      message: 'Invalid or expired token',
    })
  })

  it('falls back to statusText when the error body is not JSON', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      statusText: 'Internal Server Error',
      json: async () => {
        throw new Error('not json')
      },
    })
    vi.stubGlobal('fetch', fetchMock)

    await expect(
      apiFetch('/analytics/headcount-by-department', 'token'),
    ).rejects.toBeInstanceOf(ApiError)
  })

  it('turns FastAPI validation errors into a readable message', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 422,
        statusText: 'Unprocessable Entity',
        json: async () => ({
          detail: [{ loc: ['body', 'question'], msg: 'Value error, Question must not be empty.' }],
        }),
      }),
    )

    await expect(apiPost('/ai/knowledge/query', { question: '' }, 't')).rejects.toMatchObject({
      status: 422,
      message: 'Question must not be empty.',
    })
  })

  it('reports an unreachable backend as a network error', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    await expect(apiFetch('/health/', null)).rejects.toMatchObject({
      status: NETWORK_ERROR_STATUS,
    })
  })

  it('sends the bearer token on authenticated POSTs', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)

    await apiPost('/ai/knowledge/query', { question: 'q' }, 'tok')

    expect(fetchMock).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer tok' },
      }),
    )
  })
})
