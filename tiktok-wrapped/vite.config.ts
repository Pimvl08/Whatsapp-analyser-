import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  worker: { format: 'es' },
  // Losstaand van de app in de map erboven: geen Tailwind/PostCSS-config erven
  css: { postcss: { plugins: [] } },
})
