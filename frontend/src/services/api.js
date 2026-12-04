import axios from 'axios';

export const isConfigured = Boolean(import.meta.env.VITE_API_BASE_URL?.trim());
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || '',
  timeout: 45000,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
  withXSRFToken: true,
});
api.interceptors.request.use(config => {
  if (!isConfigured) return Promise.reject(new Error('apiNotConfigured'));
  return config;
});
// Never expose backend traceback/detail strings that may echo submitted content.
export function apiError(error) {
  if (error?.message === 'apiNotConfigured') return 'apiNotConfigured';
  if (error?.code === 'ECONNABORTED') return 'requestTimeout';
  if (error?.response?.status === 401) return 'sessionExpired';
  return 'apiUnavailable';
}
export default api;
