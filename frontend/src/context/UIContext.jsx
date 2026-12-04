import { createContext, useContext, useEffect, useState } from 'react';
import { CheckCircle2, AlertCircle, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { readPreference, writePreference } from './LanguageContext';

const UIContext = createContext(null);
export const useUI = () => useContext(UIContext);
export function UIProvider({ children }) {
  const { t } = useTranslation();
  const [theme, setTheme] = useState(() => readPreference('theme', 'dark'));
  const [cloud, setCloud] = useState(() => readPreference('cloud', 'true') === 'true');
  const [storage, setStorage] = useState(() => readPreference('storage', 'true') === 'true');
  const [toasts, setToasts] = useState([]);
  useEffect(() => { document.documentElement.dataset.theme = theme; writePreference('theme', theme); }, [theme]);
  useEffect(() => writePreference('cloud', cloud), [cloud]);
  useEffect(() => writePreference('storage', storage), [storage]);
  const notify = (message, kind = 'success') => setToasts(items => [...items.slice(-3), { id: crypto.randomUUID(), message, kind }]);
  useEffect(() => {
    if (!toasts.length) return;
    const timer = setTimeout(() => setToasts(items => items.slice(1)), 6500);
    return () => clearTimeout(timer);
  }, [toasts]);
  return <UIContext.Provider value={{ theme, toggleTheme: () => setTheme(v => v === 'dark' ? 'light' : 'dark'), cloud, setCloud, storage, setStorage, notify }}>
    {children}
    <div className="toast-stack" aria-live="polite" aria-atomic="false">{toasts.map(item => <div className={`toast ${item.kind}`} key={item.id} role={item.kind === 'error' ? 'alert' : 'status'}>{item.kind === 'error' ? <AlertCircle size={20} /> : <CheckCircle2 size={20} />}<span>{item.message}</span><button className="icon-button" aria-label={t('dismiss')} onClick={() => setToasts(items => items.filter(x => x.id !== item.id))}><X size={16} /></button></div>)}</div>
  </UIContext.Provider>;
}
