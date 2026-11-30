import { apiFetch, apiPost } from './client'
import type { CurrentUser } from '../types/ai'

export interface TokenResponse {
  access_token: string
  token_type: string
}

export function login(
  email: string,
  password: string,
): Promise<TokenResponse> {
  return apiPost<TokenResponse>('/auth/login', { email, password })
}

export function getCurrentUser(token: string): Promise<CurrentUser> {
  return apiFetch<CurrentUser>('/auth/me', token)
}
