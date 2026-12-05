import api from './api';
export const authService = {
  register: data => api.post('/api/auth/register', data).then(r => r.data),
  login: data => api.post('/api/auth/login', data).then(r => r.data),
  me: () => api.get('/api/auth/me').then(r => r.data.user || r.data),
  logout: () => api.post('/api/auth/logout'),
  profile: () => api.get('/api/user/profile').then(r => r.data.user || r.data),
  updateProfile: data => api.patch('/api/user/profile', data).then(r => r.data.user || r.data),
  privacy: () => api.get('/api/user/privacy').then(r => r.data),
  updatePrivacy: data => api.patch('/api/user/privacy', data).then(r => r.data),
  deleteAccount: () => api.delete('/api/user/account', { headers: { 'X-Confirm-Account-Deletion': 'DELETE' } }),
};
