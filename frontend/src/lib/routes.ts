import { useEffect, useState } from 'react'

/**
 * Every page in the app. Hash-based routing keeps deep links working
 * under both `vite` and `vite preview` without a router dependency or
 * any server rewrite configuration.
 */
export const ROUTES = [
  {
    path: '/',
    label: 'Executive Overview',
    description: 'Headline figures across the business, straight from the database.',
  },
  {
    path: '/analytics',
    label: 'Business Analytics',
    description: 'Workforce, project, campaign and KPI breakdowns.',
  },
  {
    path: '/knowledge',
    label: 'Knowledge Assistant',
    description: 'Ask questions about the project documentation and get cited passages.',
  },
  {
    path: '/decision',
    label: 'Decision Assistant',
    description: 'A multi-agent workflow that combines analytics, forecasting status and documentation.',
  },
  {
    path: '/prediction',
    label: 'Revenue Prediction',
    description: 'Status of the campaign-revenue model and the data it needs.',
  },
  {
    path: '/system',
    label: 'System & Data Status',
    description: 'Database, data-load and feature availability.',
  },
] as const

export type RoutePath = (typeof ROUTES)[number]['path']

function currentPath(): RoutePath {
  const raw = window.location.hash.replace(/^#/, '') || '/'
  const match = ROUTES.find((route) => route.path === raw)

  return match ? match.path : '/'
}

export function navigate(path: RoutePath) {
  window.location.hash = path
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
