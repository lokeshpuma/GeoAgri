import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/**
 * MapLibre GL v6 ships an ESM worker (`maplibre-gl-worker.mjs`) that imports
 * `./maplibre-gl-shared.mjs`. When Rollup bundles MapLibre into
 * `assets/vendor-maplibre-*.js`, it resolves the worker relative to that chunk
 * URL (`/assets/maplibre-gl-worker.mjs`), which Vite does not emit by default.
 * Without these two files, Vercel's SPA rewrite serves `index.html` for the
 * worker and ALL GeoJSON layers (TerraDraw polygons/lines/points) fail to render.
 */
function emitMaplibreWorker(): Plugin {
  const files = ['maplibre-gl-worker.mjs', 'maplibre-gl-shared.mjs'];
  return {
    name: 'emit-maplibre-v6-worker',
    apply: 'build',
    generateBundle() {
      const distDir = path.resolve(__dirname, 'node_modules/maplibre-gl/dist');
      for (const file of files) {
        this.emitFile({
          type: 'asset',
          fileName: `assets/${file}`,
          source: fs.readFileSync(path.join(distDir, file)),
        });
      }
    },
  };
}

export default defineConfig({
  plugins: [react(), emitMaplibreWorker()],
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
