import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  retries: 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: { baseURL: "http://127.0.0.1:59187", trace: "retain-on-failure", screenshot: "only-on-failure" },
  webServer: { command: "npm run dev -- --port 59187", url: "http://127.0.0.1:59187", reuseExistingServer: false, timeout: 60_000, env: { VITE_API_BASE_URL: process.env.E2E_API_BASE_URL || "http://127.0.0.1:8000" } },
});
