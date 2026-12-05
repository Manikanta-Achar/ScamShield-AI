import axios from 'axios';
import { apiEndpointPath, developmentApiRoot, productionApiRoot } from '../utils/apiConfig';

const baseURL = import.meta.env.PROD
  ? productionApiRoot()
  : developmentApiRoot(import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL);
export const isConfigured = Boolean(baseURL);
const api = axios.create({
  baseURL,
  timeout: 45000,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
  withXSRFToken: true,
});
let csrfToken = '';
let csrfRequest;
let refreshRequest;
async function loadCSRF() {
  csrfRequest ||= api.get('/api/auth/csrf').then(({ data }) => {
    if (typeof data.csrf_token !== 'string' || !data.csrf_token) throw new Error('apiUnavailable');
    csrfToken = data.csrf_token;
  }).finally(() => { csrfRequest = undefined; });
  await csrfRequest;
}
api.interceptors.request.use(async config => {
  if (!isConfigured) return Promise.reject(new Error('apiNotConfigured'));
  config.url = apiEndpointPath(config.url);
  if (!['get', 'head', 'options'].includes((config.method || 'get').toLowerCase())) {
    if (!csrfToken) await loadCSRF();
    config.headers.set('X-CSRFToken', csrfToken);
  }
  return config;
});
api.interceptors.response.use(response => {
  if (response.headers['content-type']?.includes('text/html')) throw new Error('apiUnavailable');
  if (typeof response.data?.csrf_token === 'string') csrfToken = response.data.csrf_token;
  if (response.config.url === '/auth/logout') csrfToken = '';
  return response;
}, async error => {
  const config = error.config;
  if (!config) throw error;
  if (error.response?.status === 403 && error.response.data?.detail === 'CSRF verification failed' && !config._csrfRetried) {
    config._csrfRetried = true;
    await loadCSRF();
    return api(config);
  }
  if (error.response?.status === 401 && !config._sessionRetried && !/\/auth\/(login|register|refresh|csrf)$/.test(config.url || '')) {
    config._sessionRetried = true;
    refreshRequest ||= api.post('/api/auth/refresh', {}).finally(() => { refreshRequest = undefined; });
    try { await refreshRequest; } catch { throw error; }
    return api(config);
  }
  throw error;
});
// Never expose backend traceback/detail strings that may echo submitted content.
export function apiError(error) {
  if (error?.message === 'apiNotConfigured') return 'apiNotConfigured';
  if (error?.code === 'ECONNABORTED') return 'requestTimeout';
  if (error?.response?.status === 401) return 'sessionExpired';
  if (error?.response?.status === 403 && error.response.data?.detail === 'Origin is not allowed') return 'authOriginNotAllowed';
  if (error?.response?.status === 403 && error.response.data?.detail === 'Report storage is disabled by the operator') return 'storageUnavailable';
  if (error?.response?.status === 429) return 'rateLimited';
  if (error?.response?.status === 503 && error.response.headers?.['x-analysis-status'] === 'UNAVAILABLE') return 'aiServiceUnavailable';
  return 'apiUnavailable';
}
export default api;
