// Local verification harness only. Vercel serves the deployed dist and rewrites.
import http from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { resolve, extname, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const target = new URL(process.env.LIVE_API_BASE_URL || 'http://127.0.0.1:8001');
const frontend = new URL(process.env.LIVE_FRONTEND_URL || 'http://localhost:5177');
if (!['127.0.0.1','localhost'].includes(target.hostname) || target.protocol !== 'http:' || target.pathname !== '/' || target.username || target.password || !['127.0.0.1','localhost'].includes(frontend.hostname)) throw new Error('The production verification harness accepts loopback URLs only.');
const root = resolve(fileURLToPath(new URL('../dist/', import.meta.url)));
const configuration = JSON.parse(await readFile(new URL('../vercel.json', import.meta.url), 'utf8'));
const securityHeaders = Object.fromEntries(configuration.headers.find(rule => rule.source === '/(.*)').headers.map(header => [header.key.toLowerCase(), header.value]));
const mime = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.ico':'image/x-icon','.wasm':'application/wasm','.gz':'application/gzip'};
const server = http.createServer(async (request,response) => {
  const path = new URL(request.url, frontend).pathname;
  if (path === '/api' || path.startsWith('/api/')) {
    const upstream = http.request(new URL(request.url, target), {method:request.method,headers:{...request.headers,host:target.host}}, incoming => {
      response.writeHead(incoming.statusCode, {...incoming.headers,...securityHeaders,'cache-control':'no-store'});
      incoming.pipe(response);
    });
    upstream.on('error', () => { response.writeHead(502,{'content-type':'application/json'}); response.end('{"detail":"Local verification backend is unavailable"}'); });
    request.pipe(upstream);
    return;
  }
  try {
    let file = resolve(root, `.${decodeURIComponent(path)}`);
    if (file !== root && !file.startsWith(root + sep)) throw new Error('Invalid path');
    if (!(await stat(file).catch(() => null))?.isFile()) {
      if (extname(path)) { response.writeHead(404); response.end(); return; }
      file = resolve(root, 'index.html');
    }
    response.writeHead(200, {...securityHeaders,'content-type':mime[extname(file)] || 'application/octet-stream','cache-control':'no-store'});
    response.end(await readFile(file));
  } catch { response.writeHead(404); response.end(); }
});
server.listen(Number(frontend.port), '127.0.0.1', () => console.log(`Local production verification: ${frontend.origin}`));
