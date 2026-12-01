import { defineConfig } from "@playwright/test";

const e2eWebPort = Number(process.env.E2E_WEB_PORT || 59187);

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  retries: 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: { baseURL: `http://127.0.0.1:${e2eWebPort}`, trace: "retain-on-failure", screenshot: "only-on-failure" },
  webServer: { command: `npm run dev -- --port ${e2eWebPort}`, url: `http://127.0.0.1:${e2eWebPort}`, reuseExistingServer: false, timeout: 60_000, env: { VITE_API_BASE_URL: process.env.E2E_API_BASE_URL || "http://127.0.0.1:8000" } },
});
