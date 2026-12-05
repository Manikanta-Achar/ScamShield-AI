import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './tests/browser',
  testIgnore: ['**/api.spec.js', '**/live.spec.js'],
  timeout: 30000,
  fullyParallel: false,
  workers: 1,
  use: { baseURL:'http://127.0.0.1:5173', channel:'chrome', headless:true, reducedMotion:'reduce', viewport:{width:1440,height:1000}, screenshot:'only-on-failure' },
  reporter:'list',
  webServer: { command:'node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort', url:'http://127.0.0.1:5173', reuseExistingServer:true, timeout:60000 },
});
