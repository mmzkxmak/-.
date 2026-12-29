import { defineConfig } from 'vite';

// base './' so the built game also works inside the Capacitor Android WebView.
export default defineConfig({
  base: './',
  server: { host: '0.0.0.0' },
  build: {
    target: 'es2019',
    chunkSizeWarningLimit: 4000,
    outDir: 'dist',
  },
});
