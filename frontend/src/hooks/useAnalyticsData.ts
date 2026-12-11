import { useCallback, useEffect, useState } from 'react'
import { ApiError } from '../api/client'
import { useAuth } from '../context/authState'

export interface ApiDataState<T> {
  data: T | null
  loading: boolean
  error: string | null
  /** When the current `data` was received (null until first success). */
  lastUpdated: Date | null
  reload: () => void
}

/**
 * Fetches one authenticated endpoint and exposes loading/error/data
 * state plus a `reload`. A 401 (expired or missing session) ends the
 * session so the sign-in page explains what happened, rather than
 * showing a raw error.
 */
export function useApiData<T>(
  fetcher: () => Promise<T>,
): ApiDataState<T> {
  const { isAuthenticated, expireSession } = useAuth()
  const [reloadCount, setReloadCount] = useState(0)
  const [state, setState] = useState<Omit<ApiDataState<T>, 'reload'>>({
    data: null,
    loading: true,
    error: null,
    lastUpdated: null,
  })

  const reload = useCallback(() => setReloadCount((count) => count + 1), [])

  useEffect(() => {
    if (!isAuthenticated) {
      return
    }

    let cancelled = false
    setState((previous) => ({ ...previous, loading: true, error: null }))

    fetcher()
      .then((data) => {
        if (!cancelled) {
          setState({ data, loading: false, error: null, lastUpdated: new Date() })
        }
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }

        if (error instanceof ApiError && error.status === 401) {
          expireSession()
          return
        }

        const message =
          error instanceof ApiError
            ? error.message
            : 'Unable to reach the Strategix AI backend.'

        setState({ data: null, loading: false, error: message, lastUpdated: null })
      })

    return () => {
      cancelled = true
    }
    // `fetcher` is a stable module-level function at every call site.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthenticated, reloadCount])

  return { ...state, reload }
}

/** Kept for existing call sites: the analytics endpoints use the same hook. */
export const useAnalyticsData = useApiData
