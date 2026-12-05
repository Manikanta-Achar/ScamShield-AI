import { defineConfig } from '@playwright/test';
import base from './playwright.config.js';

const frontendURL = process.env.LIVE_FRONTEND_URL || 'http://127.0.0.1:5176';
const frontendPort = new URL(frontendURL).port || '5176';

export default defineConfig({
  ...base,
  testIgnore: [],
  testMatch: '**/live.spec.js',
  timeout: 60000,
  use: { ...base.use, baseURL: frontendURL },
  webServer: {
    command: process.env.LIVE_PRODUCTION_FRONTEND === 'true' ? 'node scripts/serve-production-test.mjs' : `node node_modules/vite/bin/vite.js --host 127.0.0.1 --port ${frontendPort} --strictPort`,
    url: frontendURL,
    reuseExistingServer: Boolean(process.env.LIVE_FRONTEND_URL),
    timeout: 60000,
    env: { VITE_API_BASE_URL: process.env.LIVE_API_BASE_URL || 'http://127.0.0.1:8010' },
  },
});
