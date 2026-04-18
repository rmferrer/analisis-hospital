import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// En dev, proxyamos /api/* al backend FastAPI local en 8000.
// En producción (Vercel), /api/* lo sirve la función Python en api/index.py
// bajo el mismo dominio, así que no hace falta proxy.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
