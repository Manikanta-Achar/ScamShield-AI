import { readFileSync } from 'node:fs';
import { validateVercelConfig } from './vercel-config.mjs';
import { productionApiRoot } from '../src/utils/apiConfig.js';

try {
  validateVercelConfig(JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8')));
  productionApiRoot(process.env.VITE_API_URL);
  console.log('Vercel API forwarding configuration is ready.');
} catch (error) {
  console.error(`${error.message}\nRun npm run configure:vercel -- https://YOUR-ACTUAL-BACKEND-DOMAIN first. See docs/vercel_deployment.md.`);
  process.exitCode = 1;
}
