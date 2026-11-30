import { useCallback, useRef, useState } from 'react'
import { ApiError } from '../api/client'
import { useAuth } from '../context/authState'

interface QuestionState<T> {
  data: T | null
  loading: boolean
  error: string | null
}

/** Submit-on-demand request state for the AI pages. */
export function useQuestion<T>(
  ask: (token: string, question: string) => Promise<T>,
) {
  const { token, expireSession } = useAuth()
  const [state, setState] = useState<QuestionState<T>>({
    data: null,
    loading: false,
    error: null,
  })
  const latest = useRef(0)

  const submit = useCallback(
    async (question: string) => {
      if (!token) {
        return
      }

      const requestId = ++latest.current
      setState({ data: null, loading: true, error: null })

      try {
        const data = await ask(token, question)
        if (requestId === latest.current) {
          setState({ data, loading: false, error: null })
        }
      } catch (error) {
        if (requestId !== latest.current) {
          return
        }
        if (error instanceof ApiError && error.status === 401) {
          expireSession()
          return
        }
        setState({
          data: null,
          loading: false,
          error:
            error instanceof ApiError
              ? error.message
              : 'Unable to reach the Strategix AI backend.',
        })
      }
    },
    [ask, token, expireSession],
  )

  return { ...state, submit }
}
