import { useState, type FormEvent } from 'react'
import { useAuth } from '../context/authState'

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
      <div className="hidden w-1/2 flex-col justify-between bg-slate-900 p-12 text-white lg:flex">
        <div className="flex items-center gap-2.5">
          <span
            aria-hidden="true"
            className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600 font-bold"
          >
            S
          </span>
          <span className="text-lg font-semibold">Strategix AI</span>
        </div>
        <div className="max-w-md">
          <p className="text-3xl font-semibold leading-tight">
            Enterprise decision intelligence, grounded in your own data.
          </p>
          <ul className="mt-6 space-y-2 text-sm text-slate-300">
            <li>Executive analytics over workforce, projects, campaigns and KPIs</li>
            <li>A documentation assistant that cites its sources</li>
            <li>A multi-agent workflow that says when the evidence is missing</li>
          </ul>
        </div>
        <p className="text-xs text-slate-500">
          Case-study data is synthetic and for demonstration only.
        </p>
      </div>

      <div className="flex flex-1 items-center justify-center px-4 py-12">
        <form
          onSubmit={handleSubmit}
          aria-labelledby="sign-in-title"
          className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-8 shadow-sm"
        >
          <h1 id="sign-in-title" className="mb-1 text-xl font-semibold text-slate-900">
            Sign in to Strategix AI
          </h1>
          <p className="mb-6 text-sm text-slate-500">
            Use your Strategix AI account to open the executive dashboard.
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
            className="mb-4 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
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
            className="mb-4 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
          />

          {loginError && (
            <p role="alert" className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
              {loginError}
            </p>
          )}

          <button
            type="submit"
            disabled={isLoggingIn}
            className="w-full rounded-md bg-blue-600 px-3 py-2.5 text-sm font-medium text-white hover:bg-blue-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-50"
          >
            {isLoggingIn ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </div>
    </div>
  )
}
