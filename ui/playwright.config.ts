import { defineConfig, devices } from "@playwright/test";

// End-to-end tests against the real app: FastAPI serving the built UI.
// Run: npm run build && npx playwright test
export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1, // one shared server with a single heavy-job queue
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["list"]] : "list",
  use: { baseURL: "http://127.0.0.1:8123", viewport: { width: 1440, height: 900 }, locale: "it-IT" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } }],
  webServer: {
    command: "cd .. && .venv/bin/uvicorn simulation.api.server:app --port 8123",
    url: "http://127.0.0.1:8123/api/health",
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});
