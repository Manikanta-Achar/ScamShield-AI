import { readFileSync } from 'node:fs';
import { validateVercelConfig } from './vercel-config.mjs';
import { productionApiRoot } from '../src/utils/apiConfig.js';

try {
  validateVercelConfig(JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8')));
} catch (error) {
  console.error(`${error.message}\nRun npm run configure:vercel -- https://YOUR-ACTUAL-BACKEND-DOMAIN first. See docs/vercel_deployment.md.`);
  process.exit(1);
}

try {
  productionApiRoot(process.env.VITE_API_URL);
} catch (error) {
  console.error(`${error.message}\nIn the frontend Vercel project, set the Production environment variable VITE_API_URL to /api, then redeploy. The backend URL belongs in vercel.json's API rewrite. See docs/vercel_deployment.md.`);
  process.exit(1);
}

console.log('Vercel API forwarding configuration is ready.');
