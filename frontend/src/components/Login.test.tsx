import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../context/AuthContext'
import { Login } from './Login'
import * as authApi from '../api/auth'
import { ApiError } from '../api/client'

describe('Login', () => {
  it('submits the entered credentials', async () => {
    const loginSpy = vi
      .spyOn(authApi, 'login')
      .mockResolvedValue({ access_token: 'token123', token_type: 'bearer' })

    render(
      <AuthProvider>
        <Login />
      </AuthProvider>,
    )

    fireEvent.change(screen.getByLabelText('Email'), {
      target: { value: 'admin@strategix.ai' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'correct-password' },
    })
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() =>
      expect(loginSpy).toHaveBeenCalledWith(
        'admin@strategix.ai',
        'correct-password',
      ),
    )
  })

  it('shows an error message on invalid credentials', async () => {
    vi.spyOn(authApi, 'login').mockRejectedValue(
      new ApiError(401, 'Invalid email or password'),
    )

    render(
      <AuthProvider>
        <Login />
      </AuthProvider>,
    )

    fireEvent.change(screen.getByLabelText('Email'), {
      target: { value: 'wrong@strategix.ai' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'bad-password' },
    })
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    expect(
      await screen.findByText('Invalid email or password.'),
    ).toBeInTheDocument()
  })
})
