import { readFileSync } from 'node:fs'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode, command }) => {
  const env = loadEnv(mode, process.cwd(), '')
  // HTTPS when both certificate paths are set
  const https =
    command === 'serve' && env.HTTPS_CERT && env.HTTPS_KEY
      ? { cert: readFileSync(env.HTTPS_CERT), key: readFileSync(env.HTTPS_KEY) }
      : undefined
  return {
    plugins: [react()],
    server: {
      port: Number(env.VITE_CLIENT_PORT) || 5173,
      https,
    },
  }
})
