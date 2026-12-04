import api from './api';
export const authService = {
  register: data => api.post('/api/auth/register', data).then(r => r.data),
  login: data => api.post('/api/auth/login', data).then(r => r.data),
  me: () => api.get('/api/auth/me').then(r => r.data.user || r.data),
  logout: () => api.post('/api/auth/logout'),
  profile: () => api.get('/api/user/profile').then(r => r.data.user || r.data),
  deleteAccount: () => api.delete('/api/user/account'),
};
