import { defineConfig } from "@playwright/test";
export default defineConfig({
  workers: 1,
  timeout: 450000,
  expect: { timeout: 35000 },
  use: {
    channel: "chrome",
    viewport: { width: 1366, height: 768 },
    ignoreHTTPSErrors: process.env.MULE_E2E_CLOUD === "1",
    baseURL: process.env.MULE_E2E_CLOUD === "1" ? "https://localhost:15173" : "http://localhost:15173",
    screenshot: "only-on-failure",
  },
  testDir: "tests",
});
