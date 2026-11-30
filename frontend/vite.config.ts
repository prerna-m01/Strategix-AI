/// <reference types="vitest/config" />
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  // Backend address for the dev proxy. Override with
  // STRATEGIX_BACKEND_URL in the environment or frontend/.env.local.
  const env = loadEnv(mode, process.cwd(), '')
  const backendUrl = env.STRATEGIX_BACKEND_URL || 'http://127.0.0.1:8000'

  return {
    plugins: [react(), tailwindcss()],
    server: {
      proxy: {
        // Avoids needing CORS changes on the FastAPI backend during
        // local development: the dashboard calls relative `/api/...`
        // paths and Vite forwards them to the real backend.
        '/api': {
          target: backendUrl,
          changeOrigin: true,
        },
      },
    },
    test: {
      environment: 'jsdom',
      globals: true,
      setupFiles: './src/test/setup.ts',
    },
  }
})
