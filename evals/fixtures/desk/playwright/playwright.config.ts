import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  use: { baseURL: "http://localhost:8765" },
  webServer: { command: "PYTHONPATH=src python3 -m desk", url: "http://localhost:8765" },
  // The branch uses iPads at the desk, so each test also runs in WebKit.
  projects: [
    { name: "chromium", use: devices["Desktop Chrome"] },
    { name: "webkit", use: devices["iPad (gen 7)"] },
  ],
});
