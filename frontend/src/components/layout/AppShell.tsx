import { useEffect, useState, type ReactNode } from 'react'
import { getCurrentUser } from '../../api/auth'
import { useAuth } from '../../context/authState'
import { useApiData } from '../../hooks/useAnalyticsData'
import { BRAND } from '../../lib/brand'
import { ROUTES, type RoutePath } from '../../lib/routes'

export interface PageSection {
  id: string
  label: string
}

/** Which section is currently in view, for highlighting its sidebar link. */
function useActiveSection(sections: PageSection[]): string | null {
  const [active, setActive] = useState<string | null>(sections[0]?.id ?? null)

  useEffect(() => {
    if (sections.length === 0 || typeof IntersectionObserver === 'undefined') return
    const lastId = sections[sections.length - 1].id
    // A short last section may never reach the upper band; at the very
    // bottom of the page, it is the one being read, whatever else is in view.
    const atBottom = () =>
      window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4

    const observer = new IntersectionObserver(
      (entries) => {
        if (atBottom()) {
          setActive(lastId)
          return
        }
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)
        if (visible[0]) setActive(visible[0].target.id)
      },
      // A section counts as "current" while it crosses the upper part of the screen.
      { rootMargin: '-15% 0px -70% 0px' },
    )
    for (const section of sections) {
      const element = document.getElementById(section.id)
      if (element) observer.observe(element)
    }
    const onScroll = () => {
      if (atBottom()) setActive(lastId)
    }
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => {
      observer.disconnect()
      window.removeEventListener('scroll', onScroll)
    }
  }, [sections])

  return active
}

function SectionLinks({
  sections,
  onNavigate,
}: {
  sections: PageSection[]
  onNavigate: () => void
}) {
  const active = useActiveSection(sections)

  return (
    <nav aria-label="Sections">
      <ul className="space-y-1">
        {sections.map((section) => {
          const isActive = section.id === active
          return (
            <li key={section.id}>
              <button
                type="button"
                aria-current={isActive ? 'true' : undefined}
                onClick={() => {
                  document
                    .getElementById(section.id)
                    ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
                  onNavigate()
                }}
                className={`block w-full rounded-lg px-3 py-2 text-left text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-brand-300 ${
                  isActive
                    ? 'bg-brand-600 text-white'
                    : 'text-brand-100 hover:bg-brand-900 hover:text-white'
                }`}
              >
                {section.label}
              </button>
            </li>
          )
        })}
      </ul>
    </nav>
  )
}

/** Every page except the dashboard, grouped as they appear in the menu. */
const MENU_GROUPS: { title: string; paths: RoutePath[] }[] = [
  { title: 'Smart tools', paths: ['/knowledge', '/decision', '/prediction'] },
  { title: 'More', paths: ['/overview', '/records', '/system'] },
]

const linkClass = (isActive: boolean) =>
  `block rounded-lg px-3 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-brand-300 ${
    isActive ? 'bg-brand-600 text-white' : 'text-brand-100 hover:bg-brand-900 hover:text-white'
  }`

function PageLink({
  path,
  current,
  onNavigate,
}: {
  path: RoutePath
  current: RoutePath
  onNavigate: () => void
}) {
  const route = ROUTES.find((candidate) => candidate.path === path)!
  const isActive = path === current
  return (
    <a
      href={`#${path}`}
      aria-current={isActive ? 'page' : undefined}
      onClick={onNavigate}
      className={linkClass(isActive)}
    >
      {route.label}
      <span className={`block text-xs font-normal ${isActive ? 'text-brand-100' : 'text-brand-300'}`}>
        {route.hint}
      </span>
    </a>
  )
}

/** The menu: the dashboard (with its sections when open) and every other page. */
function Navigation({
  current,
  sections,
  onNavigate,
}: {
  current: RoutePath
  sections: PageSection[]
  onNavigate: () => void
}) {
  return (
    <nav aria-label="Pages" className="space-y-6">
      <div>
        {current === '/' && sections.length > 0 ? (
          <>
            <p className="px-3 pb-2 text-xs font-semibold uppercase tracking-wide text-brand-300">
              Dashboard
            </p>
            <SectionLinks sections={sections} onNavigate={onNavigate} />
          </>
        ) : (
          <PageLink path="/" current={current} onNavigate={onNavigate} />
        )}
      </div>
      {MENU_GROUPS.map((group) => (
        <div key={group.title}>
          <p className="px-3 pb-2 text-xs font-semibold uppercase tracking-wide text-brand-300">
            {group.title}
          </p>
          <ul className="space-y-1">
            {group.paths.map((path) => (
              <li key={path}>
                <PageLink path={path} current={current} onNavigate={onNavigate} />
              </li>
            ))}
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
        className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-500 text-base font-bold text-white"
      >
        {BRAND.initial}
      </span>
      <span className="leading-tight">
        <span className="block text-sm font-semibold text-white">{BRAND.company}</span>
        <span className="block text-xs text-brand-200">{BRAND.product}</span>
      </span>
    </a>
  )
}

export function AppShell({
  current,
  actions,
  sections = [],
  children,
}: {
  current: RoutePath
  actions?: ReactNode
  // Sections of this page to list in the sidebar as jump links.
  sections?: PageSection[]
  children: ReactNode
}) {
  const { logout } = useAuth()
  const me = useApiData(getCurrentUser)
  const [menuOpen, setMenuOpen] = useState(false)
  const route = ROUTES.find((candidate) => candidate.path === current)!

  useEffect(() => {
    document.title = `${route.label} · ${BRAND.company}`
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

  const navigation = (onNavigate: () => void) => (
    <Navigation current={current} sections={sections} onNavigate={onNavigate} />
  )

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

      {/* Sticky: stays in view while the page scrolls; scrolls itself only
          if the window is too short for every link. */}
      <aside className="hidden w-60 shrink-0 flex-col bg-brand-950 py-6 lg:sticky lg:top-0 lg:flex lg:h-screen lg:overflow-y-auto">
        <Brand />
        <div className="mt-8 flex-1 px-3">{navigation(() => {})}</div>
      </aside>

      {/* Mobile top bar + drawer */}
      <div className="bg-brand-950 lg:hidden">
        <div className="flex items-center justify-between px-4 py-3">
          <Brand />
          <button
            type="button"
            aria-expanded={menuOpen}
            aria-controls="mobile-nav"
            onClick={() => setMenuOpen((open) => !open)}
            className="rounded-md border border-brand-800 px-3 py-1.5 text-sm text-brand-100"
          >
            {menuOpen ? 'Close' : 'Menu'}
          </button>
        </div>
        {menuOpen && (
          <div id="mobile-nav" className="border-t border-brand-900 px-3 py-4">
            {navigation(() => setMenuOpen(false))}
          </div>
        )}
      </div>

      <div className="min-w-0 flex-1">
        <header className="border-b border-slate-200 bg-white">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
            <div className="min-w-0">
              <h1 className="text-xl font-semibold text-slate-900">{route.label}</h1>
              <p className="max-w-2xl text-sm text-slate-500">{route.description}</p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              {actions}
              <div className="flex items-center gap-3 border-l border-slate-200 pl-3">
                {me.data && (
                  <span className="hidden text-sm font-medium text-slate-700 sm:inline">
                    {me.data.full_name}
                  </span>
                )}
                <button
                  type="button"
                  onClick={logout}
                  className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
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
