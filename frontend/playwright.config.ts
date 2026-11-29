import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests/e2e',
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 8000 },
  reporter: 'list',
  use: {
    ...devices['iPhone 13'],
    defaultBrowserType: 'chromium',
    baseURL: process.env.FLEETOPS_E2E_URL || 'http://127.0.0.1:5173',
    ...(process.env.FLEETOPS_CHROME ? { launchOptions: { executablePath: process.env.FLEETOPS_CHROME } } : {}),
    actionTimeout: 10000,
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
})
