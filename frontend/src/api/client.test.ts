import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, NETWORK_ERROR_STATUS, apiFetch, apiPost } from './client'

describe('API client', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('returns parsed JSON and relies on the session cookie, not a token header', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => [{ department_id: 1, employee_count: 3 }],
    })
    vi.stubGlobal('fetch', fetchMock)

    const result = await apiFetch('/analytics/headcount-by-department')

    expect(result).toEqual([{ department_id: 1, employee_count: 3 }])
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toContain('/analytics/headcount-by-department')
    expect(init.credentials).toBe('same-origin')
    expect(JSON.stringify(init.headers ?? {})).not.toContain('Authorization')
  })

  it('throws an ApiError with status 401 on an unauthorized response', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        statusText: 'Unauthorized',
        json: async () => ({ detail: 'Not authenticated' }),
      }),
    )

    await expect(apiFetch('/analytics/headcount-by-department')).rejects.toMatchObject({
      status: 401,
      message: 'Not authenticated',
    })
  })

  it('falls back to statusText when the error body is not JSON', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 500,
        statusText: 'Internal Server Error',
        json: async () => {
          throw new Error('not json')
        },
      }),
    )

    await expect(apiFetch('/analytics/headcount-by-department')).rejects.toBeInstanceOf(ApiError)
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

    await expect(apiPost('/ai/knowledge/query', { question: '' })).rejects.toMatchObject({
      status: 422,
      message: 'Question must not be empty.',
    })
  })

  it('reports an unreachable backend as a network error', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    await expect(apiFetch('/health/')).rejects.toMatchObject({
      status: NETWORK_ERROR_STATUS,
    })
  })

  it('posts JSON with the session cookie', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)

    await apiPost('/ai/knowledge/query', { question: 'q' })

    expect(fetchMock).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: 'q' }),
      }),
    )
  })

  it('treats 204 No Content as success with no body', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 204,
        json: async () => {
          throw new Error('no body')
        },
      }),
    )

    await expect(apiPost('/auth/logout', {})).resolves.toBeUndefined()
  })
})
