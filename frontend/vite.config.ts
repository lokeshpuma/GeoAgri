import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const maplibreDistDir = path.resolve(__dirname, 'node_modules/maplibre-gl/dist');
const maplibreWorkerSrc = fs.readFileSync(path.join(maplibreDistDir, 'maplibre-gl-worker.mjs'));
const maplibreSharedSrc = fs.readFileSync(path.join(maplibreDistDir, 'maplibre-gl-shared.mjs'));
const maplibreWorkerHash = crypto
  .createHash('sha256')
  .update(maplibreWorkerSrc)
  .update(maplibreSharedSrc)
  .digest('hex')
  .slice(0, 10);
const maplibreWorkerDir = `maplibre/v-${maplibreWorkerHash}`;
const maplibreWorkerPublicUrl = `/${maplibreWorkerDir}/maplibre-gl-worker.mjs`;

/**
 * MapLibre GL v6 ships an ESM worker (`maplibre-gl-worker.mjs`) that imports
 * `./maplibre-gl-shared.mjs`. Emitting both under a content-hashed path and
 * calling `maplibregl.setWorkerUrl(...)` guarantees:
 * 1) Vercel serves real JS (never SPA fallback `index.html`).
 * 2) Clients never get stuck on a previously cached immutable `text/html` worker response.
 */
function emitMaplibreWorker(): Plugin {
  return {
    name: 'emit-maplibre-v6-worker',
    apply: 'build',
    generateBundle() {
      this.emitFile({
        type: 'asset',
        fileName: `${maplibreWorkerDir}/maplibre-gl-worker.mjs`,
        source: maplibreWorkerSrc,
      });
      this.emitFile({
        type: 'asset',
        fileName: `${maplibreWorkerDir}/maplibre-gl-shared.mjs`,
        source: maplibreSharedSrc,
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), emitMaplibreWorker()],
  define: {
    __MAPLIBRE_WORKER_URL__: JSON.stringify(maplibreWorkerPublicUrl),
  },
  optimizeDeps: {
    exclude: ['maplibre-gl']
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.{test,spec}.{ts,tsx}'],
    exclude: ['e2e/**', 'node_modules/**']
  },
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  },
  build: {
    chunkSizeWarningLimit: 1200,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/maplibre-gl')) {
            return 'vendor-maplibre';
          }
          if (id.includes('node_modules/terra-draw')) {
            return 'vendor-terradraw';
          }
          if (id.includes('node_modules/recharts') || id.includes('node_modules/d3-') || id.includes('node_modules/victory')) {
            return 'vendor-charts';
          }
          if (id.includes('node_modules/@turf')) {
            return 'vendor-turf';
          }
          if (id.includes('node_modules/lucide-react')) {
            return 'vendor-icons';
          }
          if (id.includes('node_modules/react') || id.includes('node_modules/react-dom')) {
            return 'vendor-react';
          }
        }
      }
    }
  }
});
