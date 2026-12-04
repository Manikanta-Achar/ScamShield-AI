import { defineConfig } from '@playwright/test';
import base from './playwright.config.js';
export default defineConfig({
  ...base, testIgnore: [], testMatch:'**/api.spec.js',
  use:{...base.use,baseURL:'http://127.0.0.1:5174'},
  webServer: undefined,
});
