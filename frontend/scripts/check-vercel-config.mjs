import { readFileSync } from 'node:fs';
import { validateVercelConfig } from './vercel-config.mjs';
import { productionApiRoot } from '../src/utils/apiConfig.js';

try {
  validateVercelConfig(JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8')));
} catch (error) {
  console.error(`${error.message}\nRun npm run configure:vercel -- https://YOUR-ACTUAL-BACKEND-DOMAIN first. See docs/vercel_deployment.md.`);
  process.exit(1);
}

const configuredApi = process.env.VITE_API_URL?.trim().replace(/\/+$/, '');
if (configuredApi && configuredApi !== productionApiRoot()) {
  console.warn('Production uses /api and ignores VITE_API_URL. The backend address is configured in vercel.json; local development still uses VITE_API_URL.');
}

console.log('Vercel API forwarding configuration is ready.');
