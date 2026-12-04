import { createContext, useContext, useEffect, useState } from 'react';
import { useAuth } from './AuthContext';
import { reportService } from '../services/reportService';

const ReportContext = createContext(null);
export const useReports = () => useContext(ReportContext);
export function ReportProvider({ children }) {
  const { user, demo } = useAuth();
  const [reports, setReports] = useState({});
  const [loading, setLoading] = useState(Boolean(user));
  const [error, setError] = useState(null);
  const load = async () => {
    if (!user) return;
    setLoading(true); setError(null);
    try {
      const items = await reportService.list();
      setReports(previous => ({ ...Object.fromEntries(Object.values(previous).filter(r => !r.saved).map(r => [r.id, r])), ...Object.fromEntries(items.map(r => [r.id, r])) }));
    } catch (e) { setError(e); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, [user?.id]);
  const add = report => setReports(previous => ({ ...previous, [report.id]: report }));
  const save = async report => {
    const response = demo ? {} : await reportService.save(report);
    const id = String(response.id || response.report?.id || report.id);
    setReports(previous => {
      const updated = { ...previous }; delete updated[report.id];
      return { ...updated, [id]: { ...report, id, saved: true } };
    });
    return id;
  };
  const remove = async id => {
    if (!demo) await reportService.delete(id);
    setReports(previous => { const updated = { ...previous }; delete updated[id]; return updated; });
  };
  const clear = async () => {
    // Refresh first, so reports from another tab are included in the deletion request.
    const saved = demo ? Object.values(reports).filter(r => r.saved) : await reportService.list();
    for (const report of saved) await remove(report.id);
  };
  return <ReportContext.Provider value={{ reports: Object.values(reports).sort((a,b) => new Date(b.createdAt) - new Date(a.createdAt)), loading, error, reload: load, add, save, remove, clear }}>{children}</ReportContext.Provider>;
}
