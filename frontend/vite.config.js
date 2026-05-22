import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    open: false,
    proxy: {
      '/overview': 'http://127.0.0.1:8000',
      '/stocks': 'http://127.0.0.1:8000',
      '/alerts': 'http://127.0.0.1:8000',
      '/sectors': 'http://127.0.0.1:8000',
      '/research': 'http://127.0.0.1:8000',
      '/portfolio': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000',
      '/history': 'http://127.0.0.1:8000',
    },
  },
})
