import { readFileSync, writeFileSync } from 'node:fs';
import { backendOrigin, validateVercelConfig } from './vercel-config.mjs';

const path = new URL('../vercel.json', import.meta.url);
try {
  const config = JSON.parse(readFileSync(path, 'utf8'));
  const origin = backendOrigin(process.argv[2]);
  config.rewrites[0].destination = `${origin}/api/:path*`;
  validateVercelConfig(config);
  writeFileSync(path, `${JSON.stringify(config, null, 2)}\n`);
  console.log(`Configured API forwarding to ${origin}/api. Review and commit vercel.json before deploying.`);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
