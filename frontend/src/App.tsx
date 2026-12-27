import { Login } from './components/Login'
import { AuthProvider } from './context/AuthContext'
import { useAuth } from './context/authState'
import { useRoute, type RoutePath } from './lib/routes'
import { DashboardPage } from './pages/DashboardPage'
import { DecisionPage } from './pages/DecisionPage'
import { KnowledgePage } from './pages/KnowledgePage'
import { OverviewPage } from './pages/OverviewPage'
import { PredictionPage } from './pages/PredictionPage'
import { RecordsPage } from './pages/RecordsPage'
import { SystemPage } from './pages/SystemPage'

const PAGES: Record<RoutePath, () => React.JSX.Element> = {
  '/': DashboardPage,
  '/overview': OverviewPage,
  '/knowledge': KnowledgePage,
  '/decision': DecisionPage,
  '/prediction': PredictionPage,
  '/records': RecordsPage,
  '/system': SystemPage,
}

function AppContent() {
  const { isAuthenticated, isCheckingSession } = useAuth()
  const route = useRoute()

  // Every page is protected: without a session the sign-in page is
  // shown in place of whatever route was requested, and the route is
  // kept so the user lands back on it after signing in.
  if (isCheckingSession) {
    return (
      <p role="status" className="flex min-h-screen items-center justify-center text-sm text-slate-500">
        Loading…
      </p>
    )
  }

  if (!isAuthenticated) {
    return <Login />
  }

  const Page = PAGES[route]
  return <Page />
}

export function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  )
}

export default App
