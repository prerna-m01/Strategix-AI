/**
 * Reads the `exp` claim of a JWT so the UI can sign out when the
 * session ends. This only decodes the payload; it does not (and
 * cannot) verify the signature -- the backend does that on every call.
 * Returns null when the token is not a decodable JWT or has no expiry.
 */
export function getTokenExpiry(token: string): number | null {
  const parts = token.split('.')

  if (parts.length !== 3) {
    return null
  }

  try {
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const padded = base64.padEnd(Math.ceil(base64.length / 4) * 4, '=')
    const payload = JSON.parse(atob(padded)) as { exp?: unknown }

    return typeof payload.exp === 'number' ? payload.exp * 1000 : null
  } catch {
    return null
  }
}

export function isTokenExpired(token: string, now = Date.now()): boolean {
  const expiry = getTokenExpiry(token)

  return expiry !== null && expiry <= now
}
