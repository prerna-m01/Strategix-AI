const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
    this.name = 'ApiError'
  }
}

export async function apiFetch<T>(
  path: string,
  token: string | null,
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })

  if (!response.ok) {
    let detail = response.statusText

    try {
      const body = await response.json()
      detail = body.detail ?? detail
    } catch {
      // Response body wasn't JSON — fall back to statusText.
    }

    throw new ApiError(response.status, detail)
  }

  return response.json() as Promise<T>
}

export async function apiPost<T>(
  path: string,
  data: unknown,
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })

  if (!response.ok) {
    let detail = response.statusText

    try {
      const body = await response.json()
      detail = body.detail ?? detail
    } catch {
      // Response body wasn't JSON — fall back to statusText.
    }

    throw new ApiError(response.status, detail)
  }

  return response.json() as Promise<T>
}
