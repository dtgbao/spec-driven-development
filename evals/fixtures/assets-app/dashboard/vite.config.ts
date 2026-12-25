/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// npm run dev: set the variables of dev.env first
const app = `http://127.0.0.1:${process.env.APP_PORT ?? 8000}`;

export default defineConfig({
  plugins: [react()],
  server: {
    port: Number(process.env.DASHBOARD_PORT ?? 5173),
    proxy: { "/api": app, "/sign-in": app, "/dev": app },
  },
  test: { environment: "jsdom", globals: true, setupFiles: "src/test-setup.ts" },
});
