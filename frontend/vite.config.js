import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
const api = process.env.VITE_API_URL || "http://localhost:8000";
// In development the browser talks to Vite, which forwards API calls to FastAPI (no CORS setup needed).
export default defineConfig({ plugins: [react()], server: { port: 5173, proxy: { "/auth": api, "/console": api, "/v1": api, "/health": api } } });
