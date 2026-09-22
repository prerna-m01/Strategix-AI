import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { login as loginRequest } from '../api/auth'
import { ApiError } from '../api/client'

const TOKEN_STORAGE_KEY = 'strategix_ai_token'

interface AuthContextValue {
  token: string | null
  isAuthenticated: boolean
  loginError: string | null
  isLoggingIn: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | undefined>(
  undefined,
)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(TOKEN_STORAGE_KEY),
  )
  const [loginError, setLoginError] = useState<string | null>(null)
  const [isLoggingIn, setIsLoggingIn] = useState(false)

  const logout = useCallback(() => {
    setToken(null)
    localStorage.removeItem(TOKEN_STORAGE_KEY)
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    setIsLoggingIn(true)
    setLoginError(null)

    try {
      const response = await loginRequest(email, password)
      setToken(response.access_token)
      localStorage.setItem(TOKEN_STORAGE_KEY, response.access_token)
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setLoginError('Invalid email or password.')
      } else {
        setLoginError('Unable to reach the Strategix AI backend.')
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
      login,
      logout,
    }),
    [token, loginError, isLoggingIn, login, logout],
  )

  return (
    <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }

  return context
}
