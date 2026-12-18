import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
  server: { port: 3101, proxy: { '/api': 'http://127.0.0.1:8101' } },
  preview: { port: 3101, strictPort: true, host: '127.0.0.1', proxy: { '/api': 'http://127.0.0.1:8101' } },
  build: { chunkSizeWarningLimit: 4000, rollupOptions: { output: { manualChunks(id: string) { if (id.includes('node_modules/three/') ) return 'three'; if (id.includes('monaco-editor')) return 'monaco'; if (id.includes('node_modules/recharts') || id.includes('node_modules/d3-')) return 'charts' } } } },
})
