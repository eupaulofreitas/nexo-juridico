import { defineConfig } from 'vite'

export default defineConfig({
  server: { host: '127.0.0.1', proxy: { '/health': 'http://127.0.0.1:8765', '/v1': 'http://127.0.0.1:8765' } },
})
