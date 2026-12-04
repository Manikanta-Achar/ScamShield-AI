import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { createServer } from 'vite';
const require = createRequire(import.meta.url);
process.env.VITE_API_BASE_URL = 'http://127.0.0.1:5174';
const server = await createServer({ server:{host:'127.0.0.1',port:5174,strictPort:true} });
try {
  await server.listen();
  const child = spawn(process.execPath,[require.resolve('@playwright/test/cli'),'test','--config','playwright.api.config.js'],{stdio:'inherit'});
  process.exitCode = await new Promise((resolve,reject) => { child.once('error',reject); child.once('exit',code => resolve(code ?? 1)); });
} finally { await server.close(); }
