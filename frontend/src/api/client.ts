const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

const DEFAULT_TIMEOUT_MS = 30_000

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
    this.name = 'ApiError'
  }
}

/** status 0 = the request never got an HTTP response. */
export const NETWORK_ERROR_STATUS = 0

function describeDetail(detail: unknown, fallback: string): string {
  if (typeof detail === 'string') {
    return detail
  }

  // FastAPI validation errors: [{ loc, msg, ... }, ...]
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) =>
        item && typeof item === 'object' && 'msg' in item
          ? String((item as { msg: unknown }).msg).replace(/^Value error, /, '')
          : null,
      )
      .filter(Boolean)

    if (messages.length > 0) {
      return messages.join(' ')
    }
  }

  return fallback
}

async function request<T>(
  path: string,
  init: RequestInit,
  timeoutMs: number,
): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)

  let response: Response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      signal: controller.signal,
    })
  } catch (error) {
    const timedOut = error instanceof DOMException && error.name === 'AbortError'

    throw new ApiError(
      NETWORK_ERROR_STATUS,
      timedOut
        ? 'The request timed out. The backend may be busy or unreachable.'
        : 'Unable to reach the Strategix AI backend. Is it running on port 8000?',
    )
  } finally {
    clearTimeout(timer)
  }

  if (!response.ok) {
    let detail = response.statusText || `HTTP ${response.status}`

    try {
      const body = await response.json()
      detail = describeDetail(body.detail, detail)
    } catch {
      // Response body wasn't JSON — fall back to statusText.
    }

    throw new ApiError(response.status, detail)
  }

  return response.json() as Promise<T>
}

export async function apiFetch<T>(
  path: string,
  token: string | null,
  timeoutMs = DEFAULT_TIMEOUT_MS,
): Promise<T> {
  return request<T>(
    path,
    { headers: token ? { Authorization: `Bearer ${token}` } : {} },
    timeoutMs,
  )
}

export async function apiPost<T>(
  path: string,
  data: unknown,
  token: string | null = null,
  timeoutMs = DEFAULT_TIMEOUT_MS,
): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  return request<T>(
    path,
    { method: 'POST', headers, body: JSON.stringify(data) },
    timeoutMs,
  )
}
