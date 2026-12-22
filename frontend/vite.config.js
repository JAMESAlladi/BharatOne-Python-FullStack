/**
 * BharatOne - Vite Configuration
 *
 * React frontend development and build configuration.
 */

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { fileURLToPath, URL } from "node:url";

export default defineConfig({

  // Frontend plugins
  plugins: [
    react(),
    tailwindcss(),
  ],

  // Path aliases
  resolve: {
    alias: {
      "@": fileURLToPath(
        new URL("./src", import.meta.url)
      ),
    },
  },

  // Development server
  server: {
    host: "localhost",
    port: 5173,
    strictPort: true,

    // Django backend API proxy
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },

      "/media": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },

  // Production build
  build: {
    outDir: "dist",
    assetsDir: "assets",
    sourcemap: false,
    minify: "esbuild",
    target: "es2022",
  },

  // Production build preview
  preview: {
    host: "localhost",
    port: 4173,
  },

  // Frontend testing
  test: {
    environment: "jsdom",
    globals: true,
  },
});
