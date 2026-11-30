import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { login as loginRequest } from '../api/auth'
import { ApiError, NETWORK_ERROR_STATUS } from '../api/client'
import { getTokenExpiry, isTokenExpired } from '../lib/jwt'
import { AuthContext, type SignedOutReason } from './authState'

const TOKEN_STORAGE_KEY = 'strategix_ai_token'
const MAX_TIMEOUT_MS = 2 ** 31 - 1

function readStoredToken(): { token: string | null; expired: boolean } {
  let stored: string | null = null

  try {
    stored = localStorage.getItem(TOKEN_STORAGE_KEY)
  } catch {
    return { token: null, expired: false }
  }

  if (stored && isTokenExpired(stored)) {
    try {
      localStorage.removeItem(TOKEN_STORAGE_KEY)
    } catch {
      // Storage unavailable; the in-memory state is still cleared.
    }
    return { token: null, expired: true }
  }

  return { token: stored, expired: false }
}

function writeStoredToken(token: string | null) {
  try {
    if (token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, token)
    } else {
      localStorage.removeItem(TOKEN_STORAGE_KEY)
    }
  } catch {
    // Private mode / blocked storage: the session simply won't persist.
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [initial] = useState(readStoredToken)
  const [token, setToken] = useState<string | null>(initial.token)
  const [signedOutReason, setSignedOutReason] = useState<SignedOutReason>(
    initial.expired ? 'expired' : null,
  )
  const [loginError, setLoginError] = useState<string | null>(null)
  const [isLoggingIn, setIsLoggingIn] = useState(false)

  const endSession = useCallback((reason: SignedOutReason) => {
    setToken(null)
    setSignedOutReason(reason)
    writeStoredToken(null)
  }, [])

  const logout = useCallback(() => endSession('signed_out'), [endSession])
  const expireSession = useCallback(() => endSession('expired'), [endSession])

  // Sign out at the moment the token expires rather than waiting for
  // the next request to fail.
  useEffect(() => {
    if (!token) {
      return
    }

    const expiry = getTokenExpiry(token)
    if (expiry === null) {
      return
    }

    const remaining = Math.max(expiry - Date.now(), 0)

    // setTimeout overflows above 2^31-1 ms (~24.8 days) and would fire
    // immediately; for such long-lived tokens rely on the backend's 401.
    if (remaining > MAX_TIMEOUT_MS) {
      return
    }

    const timer = setTimeout(expireSession, remaining)
    return () => clearTimeout(timer)
  }, [token, expireSession])

  const login = useCallback(async (email: string, password: string) => {
    setIsLoggingIn(true)
    setLoginError(null)

    try {
      const response = await loginRequest(email, password)
      if (typeof response?.access_token !== 'string' || !response.access_token) {
        throw new ApiError(502, 'The backend returned no access token.')
      }
      setToken(response.access_token)
      setSignedOutReason(null)
      writeStoredToken(response.access_token)
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setLoginError('Invalid email or password.')
      } else if (error instanceof ApiError && error.status === 422) {
        setLoginError('Enter a valid email address and password.')
      } else if (
        error instanceof ApiError &&
        error.status !== NETWORK_ERROR_STATUS
      ) {
        setLoginError(`Sign-in failed (HTTP ${error.status}). Try again shortly.`)
      } else {
        setLoginError(
          'Unable to reach the Strategix AI backend. Check that it is running.',
        )
      }
      throw error
    } finally {
      setIsLoggingIn(false)
    }
  }, [])

  const value = useMemo(
    () => ({
      token,
      isAuthenticated: token !== null,
      loginError,
      isLoggingIn,
      signedOutReason,
      login,
      logout,
      expireSession,
    }),
    [token, loginError, isLoggingIn, signedOutReason, login, logout, expireSession],
  )

  return (
    <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
  )
}
