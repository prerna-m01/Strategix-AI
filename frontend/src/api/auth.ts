import { apiPost } from './client'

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
