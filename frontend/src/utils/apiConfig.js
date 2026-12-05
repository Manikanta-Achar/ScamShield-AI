// Services keep their existing /api paths. Axios uses one normalized API root.
export function productionApiRoot(value = '') {
  if (value.trim() && value.trim().replace(/\/+$/, '') !== '/api') {
    throw new Error('Production VITE_API_URL must be /api. Configure the backend in vercel.json.');
  }
  return '/api';
}

export function developmentApiRoot(value = '') {
  const configured = value.trim().replace(/\/+$/, '');
  if (!configured) return value.trim() === '/' ? '/api' : '';
  if (configured === '/api') return '/api';
  const url = new URL(configured);
  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.search || url.hash || !['', '/', '/api'].includes(url.pathname)) {
    throw new Error('Use an HTTP(S) API origin or /api without credentials, queries, or fragments.');
  }
  return `${url.origin}/api`;
}

export function apiEndpointPath(path = '') {
  return path === '/api' ? '/' : path.startsWith('/api/') ? path.slice(4) : path;
}
