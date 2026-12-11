import { useState, type FormEvent } from 'react'
import { useAuth } from '../context/authState'
import { BRAND } from '../lib/brand'

const SIGNED_OUT_MESSAGES = {
  expired: 'Your session has expired. Please sign in again.',
  signed_out: 'You have been signed out.',
}

export function Login() {
  const { login, loginError, isLoggingIn, signedOutReason } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    login(email.trim(), password).catch(() => {
      // loginError is already set by AuthContext; nothing else to do.
    })
  }

  return (
    <div className="flex min-h-screen bg-slate-50">
      <div className="hidden w-1/2 flex-col justify-between bg-brand-950 p-12 text-white lg:flex">
        <div className="flex items-center gap-2.5">
          <span
            aria-hidden="true"
            className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-500 font-bold"
          >
            {BRAND.initial}
          </span>
          <span className="text-lg font-semibold">{BRAND.company}</span>
        </div>
        <div className="max-w-md">
          <p className="text-3xl font-semibold leading-tight">
            {BRAND.tagline}
          </p>
          <ul className="mt-6 space-y-2 text-sm text-brand-100">
            <li>Which campaigns make money, and which don't</li>
            <li>How each department is doing, year by year</li>
            <li>Your people, clients and projects at a glance</li>
          </ul>
        </div>
        <p className="text-xs text-brand-300">
          Demo with fictional data.
        </p>
      </div>

      <div className="flex flex-1 items-center justify-center px-4 py-12">
        <form
          onSubmit={handleSubmit}
          aria-labelledby="sign-in-title"
          className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-8 shadow-sm"
        >
          <h1 id="sign-in-title" className="mb-1 text-xl font-semibold text-slate-900">
            Sign in to {BRAND.product}
          </h1>
          <p className="mb-6 text-sm text-slate-500">
            Use your {BRAND.company} account to open the dashboard.
          </p>

          {signedOutReason && !loginError && (
            <p
              role="status"
              className={`mb-4 rounded-md border px-3 py-2 text-sm ${
                signedOutReason === 'expired'
                  ? 'border-amber-200 bg-amber-50 text-amber-900'
                  : 'border-slate-200 bg-slate-50 text-slate-700'
              }`}
            >
              {SIGNED_OUT_MESSAGES[signedOutReason]}
            </p>
          )}

          <label
            htmlFor="email"
            className="mb-1 block text-sm font-medium text-slate-700"
          >
            Email
          </label>
          <input
            id="email"
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="mb-4 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
          />

          <label
            htmlFor="password"
            className="mb-1 block text-sm font-medium text-slate-700"
          >
            Password
          </label>
          <input
            id="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="mb-4 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
          />

          {loginError && (
            <p role="alert" className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
              {loginError}
            </p>
          )}

          <button
            type="submit"
            disabled={isLoggingIn}
            className="w-full rounded-md bg-brand-600 px-3 py-2.5 text-sm font-medium text-white hover:bg-brand-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 disabled:opacity-50"
          >
            {isLoggingIn ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </div>
    </div>
  )
}
