import '@testing-library/jest-dom/vitest'
import { configure } from '@testing-library/react'

// The first full page render takes about a second on a busy machine,
// which is the default limit for findBy* and waitFor.
configure({ asyncUtilTimeout: 4000 })

// Recharts' ResponsiveContainer needs ResizeObserver, which jsdom lacks.
if (!('ResizeObserver' in globalThis)) {
  globalThis.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  } as unknown as typeof ResizeObserver
}
