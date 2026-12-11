import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import {
  getCurrentUser,
  login as loginRequest,
  logout as logoutRequest,
} from '../api/auth'
import { ApiError, NETWORK_ERROR_STATUS } from '../api/client'
import { AuthContext, type SignedOutReason } from './authState'

// Older versions kept the token here; it is no longer used or trusted.
const LEGACY_TOKEN_KEY = 'strategix_ai_token'

type SessionStatus = 'checking' | 'signed_in' | 'signed_out'

function forgetLegacyToken() {
  try {
    localStorage.removeItem(LEGACY_TOKEN_KEY)
  } catch {
    // Storage unavailable: nothing to clean up.
  }
}

/**
 * The session lives in an HttpOnly cookie set by the backend, so page
 * scripts never hold the token. On load the app asks the backend whether
 * that cookie is still valid; any later 401 ends the session.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<SessionStatus>('checking')
  const [signedOutReason, setSignedOutReason] = useState<SignedOutReason>(null)
  const [loginError, setLoginError] = useState<string | null>(null)
  const [isLoggingIn, setIsLoggingIn] = useState(false)

  useEffect(() => {
    forgetLegacyToken()
    let cancelled = false
    getCurrentUser()
      .then(() => {
        if (!cancelled) setStatus('signed_in')
      })
      .catch(() => {
        if (!cancelled) setStatus('signed_out')
      })
    return () => {
      cancelled = true
    }
  }, [])

  const endSession = useCallback((reason: SignedOutReason) => {
    setStatus('signed_out')
    setSignedOutReason(reason)
    // Clear the cookie too; a failure here changes nothing for the user.
    logoutRequest().catch(() => {})
  }, [])

  const logout = useCallback(() => endSession('signed_out'), [endSession])
  const expireSession = useCallback(() => endSession('expired'), [endSession])

  const login = useCallback(async (email: string, password: string) => {
    setIsLoggingIn(true)
    setLoginError(null)

    try {
      await loginRequest(email, password)
      setStatus('signed_in')
      setSignedOutReason(null)
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setLoginError('Invalid email or password.')
      } else if (error instanceof ApiError && error.status === 422) {
        setLoginError('Enter a valid email address and password.')
      } else if (error instanceof ApiError && error.status !== NETWORK_ERROR_STATUS) {
        setLoginError(`Sign-in failed (HTTP ${error.status}). Try again shortly.`)
      } else {
        setLoginError('Unable to reach the server. Check that the backend is running.')
      }
      throw error
    } finally {
      setIsLoggingIn(false)
    }
  }, [])

  const value = useMemo(
    () => ({
      isAuthenticated: status === 'signed_in',
      isCheckingSession: status === 'checking',
      loginError,
      isLoggingIn,
      signedOutReason,
      login,
      logout,
      expireSession,
    }),
    [status, loginError, isLoggingIn, signedOutReason, login, logout, expireSession],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
