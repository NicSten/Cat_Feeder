import { defineConfig, devices } from '@playwright/test';
import { existsSync } from 'node:fs';
export default defineConfig({
  testDir: './test/browser', workers: 1, timeout: 30_000,
  use: { baseURL: 'http://127.0.0.1:3001', launchOptions: { executablePath: process.env.CHROMIUM_PATH || (existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : undefined), args: ['--no-sandbox'] } },
  projects: [{ name: 'desktop', use: { viewport: { width: 1365, height: 1000 } } },
    { name: 'mobile', use: { ...devices['iPhone 13'], defaultBrowserType: 'chromium' } }],
  webServer: { command: 'node server/index.js', port: 3001, reuseExistingServer: false,
    env: { HOST: '127.0.0.1', PORT: '3001', FEEDER_DATA_DIR: '.data/browser-test', FEEDER_OWNER_TOKEN: 'browser-test-owner-token-not-for-production' } },
});
