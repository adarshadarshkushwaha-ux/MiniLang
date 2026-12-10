import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The IDE talks to the FastAPI backend through /api (proxied in dev).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true } },
  },
})
