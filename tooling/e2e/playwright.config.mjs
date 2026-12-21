import { defineConfig } from "@playwright/test";

const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined;

export default defineConfig({
  testDir: "./tests",
  outputDir: "./evidence/artifacts",
  workers: 1,
  retries: 0,
  reporter: [
    ["list"],
    ["json", { outputFile: "evidence/report.json" }],
    ["html", { outputFolder: "evidence/html", open: "never" }],
  ],
  use: {
    baseURL: process.env.BASE_URL || "http://127.0.0.1:3000",
    trace: "on",
    screenshot: "on",
    video: process.env.E2E_VIDEO ? "retain-on-failure" : "off",
    launchOptions: executablePath ? { executablePath } : {},
  },
});
