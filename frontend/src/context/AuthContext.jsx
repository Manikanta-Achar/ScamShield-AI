import { createContext, useContext, useEffect, useState } from 'react';
import { authService } from '../services/authService';
import { isConfigured } from '../services/api';
import { useUI } from './UIContext';

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);
export function AuthProvider({ children }) {
  const { setStorage } = useUI();
  const [user, setUser] = useState(null);
  const [demo, setDemo] = useState(false);
  const [loading, setLoading] = useState(isConfigured);
  useEffect(() => {
    if (typeof user?.report_storage_enabled === 'boolean') setStorage(user.report_storage_enabled);
  }, [user?.id, user?.report_storage_enabled]);
  useEffect(() => {
    if (!isConfigured) return;
    let active = true;
    authService.me().then(data => { if (active && data?.id && data?.email) setUser(data); }).catch(() => {}).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);
  const login = async credentials => {
    await authService.login(credentials);
    const data = await authService.me();
    if (!data || !data.id || !data.email) throw new Error('Invalid authentication response');
    setDemo(false); setUser(data);
  };
  const logout = async () => {
    if (user) await authService.logout();
    setUser(null); setDemo(false);
  };
  const updateProfile = async fields => {
    const updated = await authService.updateProfile(fields);
    if (!updated?.id || updated.id !== user?.id) throw new Error('Invalid profile response');
    setUser(updated);
    return updated;
  };
  const updatePrivacy = async fields => {
    const updated = await authService.updatePrivacy(fields);
    if (typeof updated?.report_storage_enabled !== 'boolean') throw new Error('Invalid privacy response');
    setUser(current => current ? { ...current, report_storage_enabled: updated.report_storage_enabled } : current);
    setStorage(updated.report_storage_enabled);
    return updated;
  };
  const startDemo = () => { if (!user) setDemo(true); };
  return <AuthContext.Provider value={{ user, demo, loading, login, logout, updateProfile, updatePrivacy, startDemo, clearSession: () => { setUser(null); setDemo(false); } }}>{children}</AuthContext.Provider>;
}
