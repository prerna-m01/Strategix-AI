const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

const DEFAULT_TIMEOUT_MS = 30_000

export class ApiError extends Error {
  status: number
  /** Validation messages per request field, for showing beside inputs. */
  fields: Record<string, string>

  constructor(status: number, message: string, fields: Record<string, string> = {}) {
    super(message)
    this.status = status
    this.fields = fields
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

/** Sends the request; anything but a success throws an ApiError. */
/** FastAPI's { loc: ["body", "budget"], msg } items as { budget: msg }. */
function fieldMessages(detail: unknown): Record<string, string> {
  if (!Array.isArray(detail)) return {}
  return Object.fromEntries(
    detail
      .filter((item) => Array.isArray(item?.loc) && item.loc.length > 1 && item.loc[0] === 'body')
      .map((item) => [String(item.loc[1]), describeDetail([item], 'Invalid value.')]),
  )
}

async function send(path: string, init: RequestInit, timeoutMs: number): Promise<Response> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)

  let response: Response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      // The session is an HttpOnly cookie the browser attaches itself;
      // page scripts never see the token.
      credentials: 'same-origin',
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
    let fields: Record<string, string> = {}

    try {
      const body = await response.json()
      detail = describeDetail(body.detail, detail)
      fields = fieldMessages(body.detail)
    } catch {
      // Response body wasn't JSON — fall back to statusText.
    }

    throw new ApiError(response.status, detail, fields)
  }

  return response
}

async function request<T>(
  path: string,
  init: RequestInit,
  timeoutMs: number,
): Promise<T> {
  const response = await send(path, init, timeoutMs)

  if (response.status === 204) {
    return undefined as T
  }
  return response.json() as Promise<T>
}

export async function apiFetch<T>(
  path: string,
  timeoutMs = DEFAULT_TIMEOUT_MS,
): Promise<T> {
  return request<T>(path, {}, timeoutMs)
}

export async function apiPost<T>(
  path: string,
  data: unknown,
  timeoutMs = DEFAULT_TIMEOUT_MS,
): Promise<T> {
  return sendJson<T>('POST', path, data, timeoutMs)
}

export async function apiPut<T>(path: string, data: unknown): Promise<T> {
  return sendJson<T>('PUT', path, data, DEFAULT_TIMEOUT_MS)
}

function sendJson<T>(
  method: 'POST' | 'PUT',
  path: string,
  data: unknown,
  timeoutMs: number,
): Promise<T> {
  return request<T>(
    path,
    {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    },
    timeoutMs,
  )
}

/** Fetches a file and hands it to the browser to save. */
export async function apiDownload(path: string, fallbackName: string): Promise<void> {
  const response = await send(path, {}, DEFAULT_TIMEOUT_MS)
  const name = /filename="([^"]+)"/.exec(response.headers.get('Content-Disposition') ?? '')?.[1]
  const url = URL.createObjectURL(await response.blob())

  const link = document.createElement('a')
  link.href = url
  link.download = name ?? fallbackName
  link.click()
  URL.revokeObjectURL(url)
}
