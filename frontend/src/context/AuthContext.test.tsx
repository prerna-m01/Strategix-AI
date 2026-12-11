import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import * as authApi from '../api/auth'
import { ApiError } from '../api/client'
import { ME } from '../test/mockApi'
import { AuthProvider } from './AuthContext'
import { useAuth } from './authState'

function renderAuth() {
  return renderHook(() => useAuth(), { wrapper: AuthProvider })
}

describe('AuthContext', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.spyOn(authApi, 'logout').mockResolvedValue(undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('checks the session cookie on load and signs in when it is valid', async () => {
    vi.spyOn(authApi, 'getCurrentUser').mockResolvedValue(ME)

    const { result } = renderAuth()

    expect(result.current.isCheckingSession).toBe(true)
    await waitFor(() => expect(result.current.isAuthenticated).toBe(true))
    expect(result.current.isCheckingSession).toBe(false)
  })

  it('shows the sign-in page when there is no valid session', async () => {
    vi.spyOn(authApi, 'getCurrentUser').mockRejectedValue(new ApiError(401, 'Not authenticated'))

    const { result } = renderAuth()

    await waitFor(() => expect(result.current.isCheckingSession).toBe(false))
    expect(result.current.isAuthenticated).toBe(false)
    expect(result.current.signedOutReason).toBeNull()
  })

  it('never stores a token and removes one left by older versions', async () => {
    localStorage.setItem('strategix_ai_token', 'old-token')
    vi.spyOn(authApi, 'getCurrentUser').mockRejectedValue(new ApiError(401, 'Not authenticated'))
    vi.spyOn(authApi, 'login').mockResolvedValue({ access_token: 'secret', token_type: 'bearer' })

    const { result } = renderAuth()
    await waitFor(() => expect(result.current.isCheckingSession).toBe(false))
    await act(async () => {
      await result.current.login('admin@strategix.ai', 'password')
    })

    expect(result.current.isAuthenticated).toBe(true)
    expect(localStorage.length).toBe(0)
  })

  it('surfaces a clear error and stays signed out on invalid credentials', async () => {
    vi.spyOn(authApi, 'getCurrentUser').mockRejectedValue(new ApiError(401, 'Not authenticated'))
    vi.spyOn(authApi, 'login').mockRejectedValue(new ApiError(401, 'Invalid email or password'))

    const { result } = renderAuth()
    await waitFor(() => expect(result.current.isCheckingSession).toBe(false))
    await act(async () => {
      await result.current.login('admin@strategix.ai', 'wrong').catch(() => {})
    })

    expect(result.current.loginError).toBe('Invalid email or password.')
    expect(result.current.isAuthenticated).toBe(false)
  })

  it('logs out through the backend so the cookie is cleared', async () => {
    vi.spyOn(authApi, 'getCurrentUser').mockResolvedValue(ME)

    const { result } = renderAuth()
    await waitFor(() => expect(result.current.isAuthenticated).toBe(true))
    act(() => {
      result.current.logout()
    })

    expect(result.current.isAuthenticated).toBe(false)
    expect(result.current.signedOutReason).toBe('signed_out')
    expect(authApi.logout).toHaveBeenCalled()
  })

  it('ends the session with an "expired" reason when the backend rejects it', async () => {
    vi.spyOn(authApi, 'getCurrentUser').mockResolvedValue(ME)

    const { result } = renderAuth()
    await waitFor(() => expect(result.current.isAuthenticated).toBe(true))
    act(() => {
      result.current.expireSession()
    })

    expect(result.current.isAuthenticated).toBe(false)
    expect(result.current.signedOutReason).toBe('expired')
  })
})
