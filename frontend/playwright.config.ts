import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  timeout: 150000,
  expect: { timeout: 30000 },
  use: {
    baseURL: "http://localhost:5173",
    channel: process.env.CHROME_CHANNEL || "chrome",
    viewport: { width: 1440, height: 940 },
  },
  webServer: [
    {
      command: "npm run dev -- --strictPort",
      url: "http://localhost:5173",
      reuseExistingServer: false,
      timeout: 60000,
    },
    {
      command: "python scripts/test_server.py",
      cwd: "..",
      url: "http://127.0.0.1:8000/api/v1/health",
      timeout: 60000,
    },
  ],
});
