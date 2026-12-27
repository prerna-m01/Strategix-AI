import { vi } from 'vitest'

type Responder = (init?: RequestInit) => { status?: number; body: unknown }

/**
 * Stubs global fetch with per-path responses. Paths are matched after
 * the /api/v1 prefix; unmatched paths return [] so pages render their
 * empty states.
 */
export function mockApi(routes: Record<string, Responder | unknown>) {
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    const path = url.replace(/^.*\/api\/v1/, '')
    const route = routes[path]
    const result =
      typeof route === 'function'
        ? (route as Responder)(init)
        : route === undefined
          ? { body: [] }
          : { body: route }
    const status = result.status ?? 200

    return {
      ok: status >= 200 && status < 300,
      status,
      statusText: '',
      headers: new Headers(),
      json: async () => result.body,
      blob: async () => new Blob([String(result.body)]),
    }
  })

  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

export const ME = {
  id: 1,
  full_name: 'Dev User',
  email: 'dev@strategix.local',
  role: 'Admin',
  is_active: true,
}
