import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import * as authApi from '../api/auth'
import { ApiError } from '../api/client'
import { AuthProvider, useAuth } from './AuthContext'

describe('AuthContext', () => {
  beforeEach(() => {
    localStorage.clear()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('starts unauthenticated with no stored token', () => {
    const { result } = renderHook(() => useAuth(), {
      wrapper: AuthProvider,
    })

    expect(result.current.isAuthenticated).toBe(false)
  })

  it('stores the token and becomes authenticated on successful login', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      access_token: 'valid-token',
      token_type: 'bearer',
    })

    const { result } = renderHook(() => useAuth(), {
      wrapper: AuthProvider,
    })

    await act(async () => {
      await result.current.login('admin@strategix.ai', 'password')
    })

    expect(result.current.isAuthenticated).toBe(true)
    expect(result.current.token).toBe('valid-token')
    expect(localStorage.getItem('strategix_ai_token')).toBe('valid-token')
  })

  it('surfaces a clear error and stays unauthenticated on invalid credentials', async () => {
    vi.spyOn(authApi, 'login').mockRejectedValue(
      new ApiError(401, 'Invalid email or password'),
    )

    const { result } = renderHook(() => useAuth(), {
      wrapper: AuthProvider,
    })

    await act(async () => {
      await result.current.login('admin@strategix.ai', 'wrong').catch(() => {})
    })

    await waitFor(() =>
      expect(result.current.loginError).toBe('Invalid email or password.'),
    )
    expect(result.current.isAuthenticated).toBe(false)
  })

  it('clears the token on logout', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      access_token: 'valid-token',
      token_type: 'bearer',
    })

    const { result } = renderHook(() => useAuth(), {
      wrapper: AuthProvider,
    })

    await act(async () => {
      await result.current.login('admin@strategix.ai', 'password')
    })

    act(() => {
      result.current.logout()
    })

    expect(result.current.isAuthenticated).toBe(false)
    expect(localStorage.getItem('strategix_ai_token')).toBeNull()
  })
})
