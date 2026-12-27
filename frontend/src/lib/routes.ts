import { useEffect, useMemo, useState } from 'react'

/**
 * Every page in the app. Hash-based routing keeps deep links working
 * under both `vite` and `vite preview` without a router dependency or
 * any server rewrite configuration.
 *
 * Every page is linked from the sidebar menu (see AppShell).
 */
export const ROUTES = [
  {
    path: '/',
    label: 'Dashboard',
    hint: 'Everything on one page',
    description:
      'Campaign results, yearly performance, people and clients at a glance.',
  },
  {
    path: '/overview',
    label: 'Overview',
    hint: 'Key numbers at a glance',
    description:
      'How the business is doing in one page: people, clients, projects, and what campaigns cost versus what they earned.',
  },
  {
    path: '/knowledge',
    label: 'Ask a question',
    hint: 'Get answers in plain words',
    description:
      'Type a question in plain words and get an answer about the company or this dashboard.',
  },
  {
    path: '/decision',
    label: 'Get a recommendation',
    hint: 'Numbers, forecast and docs combined',
    description:
      'Ask a business question. Several helpers check the numbers, the forecast and the documents, then suggest next steps.',
  },
  {
    path: '/prediction',
    label: 'Revenue forecast',
    hint: 'Can we predict campaign earnings?',
    description:
      'Whether there is enough campaign history to predict how much a campaign will earn, and how accurate that prediction is.',
  },
  {
    path: '/records',
    label: 'Company records',
    hint: 'Clients, projects, campaigns, results',
    description: 'The records behind the dashboard: look up any client, project, campaign or yearly result.',
  },
  {
    path: '/system',
    label: 'System health',
    hint: 'Is the data loaded and working?',
    description:
      'Checks that the database is connected, shows how much data is loaded, and lists which features are switched on.',
  },
] as const

export type RoutePath = (typeof ROUTES)[number]['path']

function currentPath(): RoutePath {
  const raw = window.location.hash.replace(/^#/, '').split('?')[0] || '/'
  const match = ROUTES.find((route) => route.path === raw)

  return match ? match.path : '/'
}

export function navigate(path: RoutePath) {
  window.location.hash = path
}

/** The part after "?" in the hash, e.g. #/records?type=clients&id=3. */
export function useRouteParams(): URLSearchParams {
  const read = () => window.location.hash.split('?')[1] ?? ''
  const [query, setQuery] = useState(read)

  useEffect(() => {
    const onChange = () => setQuery(read())
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  return useMemo(() => new URLSearchParams(query), [query])
}

export function useRoute(): RoutePath {
  const [path, setPath] = useState<RoutePath>(currentPath)

  useEffect(() => {
    const onChange = () => setPath(currentPath())
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  return path
}
