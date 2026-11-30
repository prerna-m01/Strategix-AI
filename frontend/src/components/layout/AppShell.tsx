import { useEffect, useState, type ReactNode } from 'react'
import { getCurrentUser } from '../../api/auth'
import { useAuth } from '../../context/authState'
import { useApiData } from '../../hooks/useAnalyticsData'
import { ROUTES, type RoutePath } from '../../lib/routes'

const NAV_GROUPS: { title: string; paths: RoutePath[] }[] = [
  { title: 'Dashboards', paths: ['/', '/analytics'] },
  { title: 'AI', paths: ['/knowledge', '/decision', '/prediction'] },
  { title: 'Operations', paths: ['/system'] },
]

function NavLinks({
  current,
  onNavigate,
}: {
  current: RoutePath
  onNavigate: () => void
}) {
  return (
    <nav aria-label="Main">
      {NAV_GROUPS.map((group) => (
        <div key={group.title} className="mb-5">
          <p className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            {group.title}
          </p>
          <ul className="space-y-0.5">
            {group.paths.map((path) => {
              const route = ROUTES.find((candidate) => candidate.path === path)!
              const active = path === current

              return (
                <li key={path}>
                  <a
                    href={`#${path}`}
                    onClick={onNavigate}
                    aria-current={active ? 'page' : undefined}
                    className={`block rounded-md px-3 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-blue-400 ${
                      active
                        ? 'bg-blue-600 text-white'
                        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    }`}
                  >
                    {route.label}
                  </a>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </nav>
  )
}

function Brand() {
  return (
    <a href="#/" className="flex items-center gap-2.5 px-3">
      <span
        aria-hidden="true"
        className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-sm font-bold text-white"
      >
        S
      </span>
      <span className="leading-tight">
        <span className="block text-sm font-semibold text-white">Strategix AI</span>
        <span className="block text-[11px] text-slate-400">Decision Intelligence</span>
      </span>
    </a>
  )
}

export function AppShell({
  current,
  actions,
  children,
}: {
  current: RoutePath
  actions?: ReactNode
  children: ReactNode
}) {
  const { logout } = useAuth()
  const me = useApiData(getCurrentUser)
  const [menuOpen, setMenuOpen] = useState(false)
  const route = ROUTES.find((candidate) => candidate.path === current)!

  useEffect(() => {
    document.title = `${route.label} · Strategix AI`
  }, [route.label])

  useEffect(() => {
    if (!menuOpen) {
      return
    }
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [menuOpen])

  return (
    <div className="min-h-screen bg-slate-50 lg:flex">
      <a
        href="#main"
        onClick={(event) => {
          event.preventDefault()
          document.getElementById('main')?.focus()
        }}
        className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-white focus:px-3 focus:py-2 focus:text-sm"
      >
        Skip to content
      </a>

      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col bg-slate-900 py-5 lg:flex lg:min-h-screen">
        <Brand />
        <div className="mt-8 flex-1 px-3">
          <NavLinks current={current} onNavigate={() => {}} />
        </div>
      </aside>

      {/* Mobile top bar + drawer */}
      <div className="bg-slate-900 lg:hidden">
        <div className="flex items-center justify-between px-4 py-3">
          <Brand />
          <button
            type="button"
            aria-expanded={menuOpen}
            aria-controls="mobile-nav"
            onClick={() => setMenuOpen((open) => !open)}
            className="rounded-md border border-slate-700 px-3 py-1.5 text-sm text-slate-200"
          >
            {menuOpen ? 'Close' : 'Menu'}
          </button>
        </div>
        {menuOpen && (
          <div id="mobile-nav" className="border-t border-slate-800 px-3 py-4">
            <NavLinks current={current} onNavigate={() => setMenuOpen(false)} />
          </div>
        )}
      </div>

      <div className="min-w-0 flex-1">
        <header className="border-b border-slate-200 bg-white">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
            <div className="min-w-0">
              <h1 className="text-xl font-semibold text-slate-900">{route.label}</h1>
              <p className="text-sm text-slate-500">{route.description}</p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              {actions}
              <div className="flex items-center gap-3 border-l border-slate-200 pl-3">
                <div className="hidden text-right sm:block">
                  <p className="text-sm font-medium text-slate-800">
                    {me.data?.full_name ?? (me.loading ? 'Loading…' : 'Signed in')}
                  </p>
                  {me.data && (
                    <p className="text-xs text-slate-500">
                      {me.data.email} · {me.data.role}
                    </p>
                  )}
                </div>
                <button
                  type="button"
                  onClick={logout}
                  className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
                >
                  Sign out
                </button>
              </div>
            </div>
          </div>
        </header>

        <main id="main" tabIndex={-1} className="mx-auto max-w-7xl px-4 py-6 outline-none sm:px-6">
          {children}
        </main>
      </div>
    </div>
  )
}
