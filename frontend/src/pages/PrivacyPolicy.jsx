import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ShieldCheck, Laptop, Cloud, Database, Trash2, LockKeyhole, FileText, Info } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useUI } from '../context/UIContext';
import { useAuth } from '../context/AuthContext';
import { useReports } from '../context/ReportContext';
import { apiError } from '../services/api';
import { authService } from '../services/authService';
import { PageHeader } from '../components/UI';
import ConsentModal from '../components/ConsentModal';

function Toggle({ label, description, checked, onChange, disabled = false }) { return <div className="setting-row"><div><h3>{label}</h3><p>{description}</p></div><button type="button" role="switch" aria-checked={checked} aria-label={label} className={`toggle ${checked ? 'checked':''}`} disabled={disabled} onClick={() => onChange(!checked)}><span /></button></div>; }
export default function PrivacyPolicy({ publicView = false }) {
  const { t } = useTranslation(); const { cloud,setCloud,storage,setStorage,notify } = useUI(); const { user,demo,updatePrivacy } = useAuth(); const { reports,clear } = useReports(); const [action,setAction] = useState(null);
  const [storageAvailable,setStorageAvailable] = useState(null), [storageBusy,setStorageBusy] = useState(Boolean(user && !demo));
  useEffect(() => {
    if (!user || demo) return;
    let active = true;
    setStorageBusy(true);
    authService.privacy().then(data => {
      if (!active) return;
      if (typeof data.storage_available === 'boolean') setStorageAvailable(data.storage_available);
      if (typeof data.report_storage_enabled === 'boolean') setStorage(data.report_storage_enabled);
    }).catch(error => { if (active) notify(t(apiError(error)), 'error'); })
      .finally(() => { if (active) setStorageBusy(false); });
    return () => { active = false; };
  }, [user?.id, demo]);
  const updateStorage = async enabled => {
    setStorageBusy(true);
    try {
      if (user && !demo) await updatePrivacy({ report_storage_enabled: enabled });
      else setStorage(enabled);
    } catch (error) { notify(t(apiError(error)), 'error'); }
    finally { setStorageBusy(false); }
  };
  const confirm = async () => {
    try {
      if (action === 'history') { await clear(); setAction(null); notify(t('success')); }
      else { await authService.deleteAccount(); window.location.replace('/'); }
    } catch(e) { notify(t(apiError(e)),'error'); }
  };
  return <div className="page-enter privacy-page"><PageHeader title={t('privacyTitle')} description={t('privacySubtitle')} eyebrow={t('privacyCenter')} /><div className="privacy-flow"><section className="panel"><span className="privacy-flow-icon"><Laptop size={27} strokeWidth={1.5} /></span><div><h2>{t('onDevice')}</h2><p>{t('onDeviceDesc')}</p></div><span className="badge muted"><ShieldCheck size={12} />{t('localPrivacy')}</span></section><section className="panel"><span className="privacy-flow-icon purple"><Cloud size={27} strokeWidth={1.5} /></span><div><h2>{t('cloudAnalysis')}</h2><p>{t('cloudDesc')}</p></div></section></div><div className="privacy-settings-layout"><div><section className="panel settings-panel"><div className="panel-heading"><h2>{t('consentSettings')}</h2><LockKeyhole size={17} className="cyan-icon" /></div><div className="settings-content"><Toggle label={t('allowCloud')} description={t('allowCloudDesc')} checked={cloud} onChange={setCloud} /><Toggle label={t('allowStorage')} description={t('allowStorageDesc')} checked={storage} onChange={updateStorage} disabled={storageBusy || (!storage && storageAvailable === false)} />{storageAvailable === false && <div className="notice warning compact-notice" role="alert">{t('storageUnavailable')}</div>}<p className="preferences-note"><Info size={14} />{t('preferencesNote')}</p></div></section><section className="panel policy-panel"><div className="panel-heading"><h2>{t('privacyPolicy')}</h2><FileText size={17} className="muted-icon" /></div><p>{t('policyDesc')}</p><div className="notice warning compact-notice">{t('privacyNote')}</div></section></div><aside><section className="panel retention-panel"><Database size={24} className="cyan-icon" /><h2>{t('retention')}</h2><p>{t('retentionDesc')}</p>{publicView && <Link className="text-button" to="/login">{t('connectAccount')}</Link>}</section>{!publicView && <section className="panel danger-zone"><div><Trash2 size={20} /><h2>{t('deleteHistory')}</h2></div><p>{t('deleteHistoryDesc')}</p><button className="button secondary small" disabled={demo ? !reports.length : !user} onClick={() => setAction('history')}>{t('deleteHistory')}</button><div className="danger-separator" /><h2>{t('deleteAccount')}</h2><p>{t(demo ? 'demoAccountDelete':'deleteAccountDesc')}</p><button className="button danger-outline small" disabled={demo || !user} onClick={() => setAction('account')}>{t('deleteAccount')}</button></section>}</aside></div>{action && <ConsentModal title={t(action === 'history' ? 'deleteAllTitle':'deleteAccountTitle')} description={t(action === 'history' ? 'deleteAllDesc':'deleteAccountDesc')} destructive requireText={action === 'account'} onClose={() => setAction(null)} onConfirm={confirm} />}</div>;
}
