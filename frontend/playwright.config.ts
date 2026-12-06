import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  timeout: 60000,
  use: { baseURL: 'http://127.0.0.1:8123', headless: true, screenshot: 'only-on-failure',
    viewport: { width: 1440, height: 900 } },
})
