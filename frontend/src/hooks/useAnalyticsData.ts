import { useEffect, useState } from 'react'
import { ApiError } from '../api/client'
import { useAuth } from '../context/AuthContext'

interface AnalyticsDataState<T> {
  data: T | null
  loading: boolean
  error: string | null
}

/**
 * Fetches one analytics endpoint and exposes loading/error/data state.
 * A 401 from the API (expired/invalid token) logs the user out so the
 * login screen reappears, rather than showing a raw error.
 */
export function useAnalyticsData<T>(
  fetcher: (token: string) => Promise<T>,
): AnalyticsDataState<T> {
  const { token, logout } = useAuth()
  const [state, setState] = useState<AnalyticsDataState<T>>({
    data: null,
    loading: true,
    error: null,
  })

  useEffect(() => {
    if (!token) {
      return
    }

    let cancelled = false
    setState({ data: null, loading: true, error: null })

    fetcher(token)
      .then((data) => {
        if (!cancelled) {
          setState({ data, loading: false, error: null })
        }
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }

        if (error instanceof ApiError && error.status === 401) {
          logout()
          return
        }

        const message =
          error instanceof ApiError
            ? error.message
            : 'Unable to reach the Strategix AI backend.'

        setState({ data: null, loading: false, error: message })
      })

    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  return state
}
