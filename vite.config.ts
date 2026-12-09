import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The Django API runs on 127.0.0.1:8000. In development, Vite forwards /api to it, so the
// browser sees one origin: cookies work, and no CORS setup is needed (same as production).
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false },
    },
  },
})
