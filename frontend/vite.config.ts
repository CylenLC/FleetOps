import uni from '@dcloudio/vite-plugin-uni'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const proxy = { '/api': { target: env.FLEETOPS_DEV_API || 'http://127.0.0.1:8000', changeOrigin: true } }
  return {
    plugins: [uni()],
    server: { proxy, port: 5173, strictPort: true },
    preview: { proxy, port: 4173, strictPort: true },
  }
})
