import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [react()],
  server: {
    // Same origin in dev: the API runs separately on :8000 (`uv run pytodo`).
    proxy: { '/todos': 'http://127.0.0.1:8000' },
  },
  build: {
    // Built into the Python package so `uv run pytodo` serves it at "/".
    outDir: '../src/pytodo/adapters/web/static',
    emptyOutDir: true,
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.js'],
  },
});
