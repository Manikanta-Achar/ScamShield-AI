import { createContext, useContext, useEffect, useState } from 'react';
import { authService } from '../services/authService';
import { isConfigured } from '../services/api';

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [demo, setDemo] = useState(false);
  const [loading, setLoading] = useState(isConfigured);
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
  const startDemo = () => { if (!user) setDemo(true); };
  return <AuthContext.Provider value={{ user, demo, loading, login, logout, startDemo, clearSession: () => { setUser(null); setDemo(false); } }}>{children}</AuthContext.Provider>;
}
