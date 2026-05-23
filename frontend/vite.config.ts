import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Dev server proxies API calls to the FastAPI backend so the frontend can use
// relative URLs (no CORS juggling). The target is configurable via BACKEND_URL so
// the same proxy works locally (localhost:8000) and in Docker (http://backend:8000).
const backend = process.env.BACKEND_URL || "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: true,
    port: 5173,
    proxy: {
      "/api": backend,
      "/health": backend,
    },
  },
});
