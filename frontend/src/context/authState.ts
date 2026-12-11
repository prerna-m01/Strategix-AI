import { createContext, useContext } from 'react'

export type SignedOutReason = 'signed_out' | 'expired' | null

export interface AuthContextValue {
  isAuthenticated: boolean
  /** True while the app asks the backend whether a session exists. */
  isCheckingSession: boolean
  loginError: string | null
  isLoggingIn: boolean
  /** Why the user is looking at the sign-in page, if not a fresh visit. */
  signedOutReason: SignedOutReason
  login: (email: string, password: string) => Promise<void>
  /** User-initiated sign out. */
  logout: () => void
  /** The backend rejected the session (expired, revoked, missing). */
  expireSession: () => void
}

export const AuthContext = createContext<AuthContextValue | undefined>(
  undefined,
)

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }

  return context
}
