import { apiFetch, apiPost } from './client'
import type { CurrentUser } from '../types/ai'

/** Starts a session: the backend sets an HttpOnly cookie. */
export function login(email: string, password: string): Promise<unknown> {
  return apiPost<unknown>('/auth/login', { email, password })
}

/** Ends the session: the backend clears the cookie. */
export function logout(): Promise<void> {
  return apiPost<void>('/auth/logout', {})
}

export function getCurrentUser(): Promise<CurrentUser> {
  return apiFetch<CurrentUser>('/auth/me')
}
