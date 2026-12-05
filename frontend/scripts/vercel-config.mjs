export function backendOrigin(value) {
  let url;
  try { url = new URL(value); } catch { throw new Error('Provide the actual HTTPS backend origin.'); }
  if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash || url.pathname !== '/' || url.port || !url.hostname.includes('.') || /backend_project_url|localhost|\.invalid$|[\[\]_]/i.test(url.hostname)) {
    throw new Error('Use the actual HTTPS backend domain without a path, port, credentials, or placeholder.');
  }
  return url.origin;
}

export function validateVercelConfig(config) {
  const [api, spa, ...extra] = config.rewrites || [];
  if (extra.length || api?.source !== '/api/:path*' || spa?.source !== '/(.*)' || spa.destination !== '/index.html' || !api.destination?.endsWith('/api/:path*')) {
    throw new Error('Keep the /api rewrite, including its /api destination prefix, before the SPA fallback.');
  }
  return backendOrigin(api.destination.slice(0, -'/api/:path*'.length));
}
