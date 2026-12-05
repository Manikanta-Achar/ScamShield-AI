import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { apiEndpointPath, developmentApiRoot, productionApiRoot } from '../src/utils/apiConfig.js';
import { backendOrigin, validateVercelConfig } from '../scripts/vercel-config.mjs';

test('production always uses the same-origin API despite stale environment settings', () => {
  for (const value of ['', '/api', '/api/', 'http://localhost:8000', 'https://backend.example.com/api', '/api/api']) {
    assert.equal(productionApiRoot(value), '/api');
    assert.equal(new URL(productionApiRoot(value) + apiEndpointPath('/api/auth/login'), 'https://frontend.example.com').href, 'https://frontend.example.com/api/auth/login');
  }
});

test('Vercel preflight accepts a stale API value without logging its contents', () => {
  const result = spawnSync(process.execPath, [fileURLToPath(new URL('../scripts/check-vercel-config.mjs', import.meta.url))], {
    env: { ...process.env, VITE_API_URL: 'https://obsolete.example.com/api?token=test-only-private-value' },
    encoding: 'utf8',
  });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stderr, /Production uses \/api/);
  assert.match(result.stdout, /API forwarding configuration is ready/);
  assert.doesNotMatch(result.stdout + result.stderr, /test-only-private-value|obsolete\.example\.com/);
});

test('local API origins and legacy configuration normalize without duplicate prefixes', () => {
  assert.equal(developmentApiRoot(''), '');
  for (const value of ['/', '/api', '/api/']) assert.equal(developmentApiRoot(value), '/api');
  for (const value of ['http://localhost:8000', 'http://localhost:8000/', 'http://localhost:8000/api']) assert.equal(developmentApiRoot(value), 'http://localhost:8000/api');
  for (const value of ['https://user:secret@example.com', 'https://example.com/?token=secret', 'javascript:alert(1)']) assert.throws(() => developmentApiRoot(value));
  for (const endpoint of ['/api/auth/login', '/api/reports', '/api/scan/text']) {
    const path = apiEndpointPath(endpoint);
    assert.equal(`/api${path}`, endpoint);
    assert.equal(apiEndpointPath(path), path);
  }
});

test('deployment rejects placeholder rewrites and preserves the API prefix before SPA fallback', () => {
  const template = JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8'));
  template.rewrites[0].destination = 'https://BACKEND_PROJECT_URL/api/:path*';
  assert.throws(() => validateVercelConfig(template));
  template.rewrites[0].destination = 'https://backend.example.com/api/:path*';
  assert.equal(validateVercelConfig(template), 'https://backend.example.com');
  template.rewrites.reverse();
  assert.throws(() => validateVercelConfig(template));
});

test('backend rewrite configuration accepts only an actual HTTPS origin', () => {
  assert.equal(backendOrigin('https://backend.example.com/'), 'https://backend.example.com');
  for (const value of ['https://BACKEND_PROJECT_URL', 'http://localhost:8000', 'https://backend.invalid', 'https://user:secret@example.com', 'https://example.com/api', 'https://example.com/?secret=value']) assert.throws(() => backendOrigin(value));
});
