import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const api = { "/api": { target: "http://127.0.0.1:8102", changeOrigin: true } };
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: api },
  preview: { port: 3102, strictPort: true, host: "127.0.0.1", proxy: api },
  build: { chunkSizeWarningLimit: 1200, rollupOptions: { output: { manualChunks: { three: ["three"], r3f: ["@react-three/fiber", "@react-three/drei"] } } } },
});
