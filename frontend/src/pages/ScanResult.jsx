import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Download, Save, ScanLine, LockKeyhole, CheckCircle2, ShieldCheck, AlertTriangle, FileSearch, Globe, Clock3, Info } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useReports } from '../context/ReportContext';
import { useAuth } from '../context/AuthContext';
import { useUI } from '../context/UIContext';
import { reportService } from '../services/reportService';
import { authService } from '../services/authService';
import { apiError } from '../services/api';
import { PageHeader, EmptyState, ErrorNotice } from '../components/UI';
import Loading from '../components/Loading';
import RiskIndicator from '../components/RiskIndicator';
import EvidenceHighlight from '../components/EvidenceHighlight';
import SecurityRecommendations from '../components/SecurityRecommendations';
import ConsentModal from '../components/ConsentModal';

export default function ScanResult() {
  const { id } = useParams(); const { t,i18n } = useTranslation(); const { reports,add,save } = useReports(); const { demo,updatePrivacy } = useAuth(); const { storage,notify } = useUI(); const navigate = useNavigate();
  const report = reports.find(r => r.id === id); const [fetching,setFetching] = useState(false), [error,setError] = useState(false), [saving,setSaving] = useState(false);
  const [saveError,setSaveError] = useState(null);
  useEffect(() => {
    if (report || demo) return;
    let active = true; setFetching(true); setError(false);
    reportService.get(id).then(r => { if (active) add(r); }).catch(() => { if (active) setError(true); }).finally(() => { if (active) setFetching(false); });
    return () => { active = false; };
  },[id,demo]);
  if (fetching) return <Loading />;
  if (!report) return <>{error && <ErrorNotice />}<EmptyState title={t('reportMissing')} description={t('reportMissingDesc')} icon={FileSearch}><Link className="button primary" to="/app/scan">{t('newScan')}</Link></EmptyState></>;
  const download = () => {
    const content = [t('sampleReport'),report.demo ? t('demoNotice') : '',`${t('date')}: ${report.createdAt}`,`${t('riskLevel')}: ${t(report.risk)}`,report.riskScore !== null ? `${t('riskScore')}: ${report.riskScore}` : '',`${t('category')}: ${report.category || t('unknown')}`,`${t('summary')}: ${report.summary || t('noExplanation')}`,`\n${t('sanitized')}:\n${report.text}`,`\n${t('warningSigns')}:`,...report.evidence.map(e => `- ${e.label}: ${e.explanation}`),`\n${t('recommendations')}:`,...(report.recommendations.length ? report.recommendations : [1,2,3,4,5].map(n => t(`rec${n}`))).map(r => `- ${r}`),'https://cybercrime.gov.in/',`\n${t('privacySummary')}: ${report.privacy?.reviewed ? t(report.privacy.maskedCount ? 'maskedApplied':'noPatterns') : t('unknown')}`,t('footerNote')].filter(Boolean).join('\n');
    const url = URL.createObjectURL(new Blob([content],{type:'text/plain;charset=utf-8'})); const anchor = document.createElement('a'); anchor.href = url; anchor.download = `ScamShield-${report.id.replace(/[^a-z0-9-]/gi,'').slice(0,40)}.txt`; anchor.click(); setTimeout(() => URL.revokeObjectURL(url),1000);
  };
  const requestSave = async () => {
    setSaveError(null);
    if (!demo && !report.saveToken) {
      try {
        const privacy = await authService.privacy();
        setSaveError(privacy.storage_available === false ? 'storageUnavailable' : 'reportNeedsRescan');
      } catch (error) { setSaveError(apiError(error)); }
      return;
    }
    setSaving(true);
  };
  const confirmSave = async () => {
    try {
      if (!demo && !storage) await updatePrivacy({ report_storage_enabled: true });
      const newId = await save(report);
      setSaving(false); notify(t('reportSaved'));
      if (newId !== id) navigate(`/app/reports/${newId}`,{replace:true});
    } catch (error) { setSaving(false); setSaveError(apiError(error)); }
  };
  return <div className="page-enter"><PageHeader title={t('reportTitle')} description={t('reportSubtitle')} eyebrow={report.demo ? t('example') : t('sampleReport')}><Link className="button secondary small" to="/app/scan"><ScanLine size={16} />{t('newScan')}</Link></PageHeader><section className={`panel report-overview report-risk-${report.risk}`}><RiskIndicator risk={report.risk} large score={report.riskScore} /><div className="report-meta"><span><Clock3 size={13} />{new Date(report.createdAt).toLocaleString(i18n.language === 'kn'?'kn-IN':'en-IN',{dateStyle:'medium',timeStyle:'short'})}</span><span className="badge muted">{t(`${report.type}Scanner`)}</span>{report.analysisMode && <span className="badge muted">{t(report.analysisMode === 'RULE_BASED' ? 'ruleBasedAnalysis' : 'aiAnalysis')}</span>}{report.aiStatus === 'UNAVAILABLE' && <span className="badge muted">{t('aiServiceUnavailable')}</span>}{report.demo && <span className="badge demo-badge">{t('demo')}</span>}</div>{report.uncertainty?.length > 0 && <div className="notice warning compact-notice">{report.uncertainty.map((warning, index) => <p key={index}>{warning}</p>)}</div>}{report.riskScore !== null && <p className="score-disclaimer">{t('scoreNote')}</p>}</section><div className="report-grid"><div className="report-primary"><section className="panel"><div className="panel-heading"><h2>{t('summary')}</h2><FileSearch size={17} className="muted-icon" /></div><div className="report-section-content"><div className="summary-meta"><div><span>{t('category')}</span><strong>{report.category || t('unknown')}</strong></div><div><span>{t('detectedLanguage')}</span><strong>{(report.detectedLanguage || report.language) === 'kn' ? 'ಕನ್ನಡ' : (report.detectedLanguage || report.language) === 'en' ? 'English' : report.detectedLanguage === 'mixed' ? t('mixedLanguage') : report.detectedLanguage === 'kn-Latn' ? t('romanizedKannada') : t('unknown')}</strong></div></div><p>{report.summary || t('noExplanation')}</p></div></section><section className="panel"><div className="panel-heading"><h2>{t('warningSigns')}</h2><span>{report.evidence.length}</span></div><div className="evidence-list">{report.evidence.length ? report.evidence.map((item,i) => <div className="evidence-card" key={i}><span><AlertTriangle size={18} /></span><div><h3>{item.label}</h3>{item.source && <span className="badge muted">{t(item.source === 'AI' ? 'aiEvidence' : 'ruleEvidence')}</span>}<p>{item.explanation}</p>{item.phrase && <q>{item.phrase}</q>}</div></div>) : <p className="no-evidence">{t('noEvidence')}</p>}</div></section><section className="panel"><div className="panel-heading"><h2>{t('evidenceTitle')}</h2></div><div className="report-section-content"><EvidenceHighlight text={report.text} evidence={report.evidence} /></div></section><section className="panel"><div className="panel-heading"><h2>{t('urlAnalysis')}</h2><Globe size={17} className="muted-icon" /></div><div className="report-section-content">{report.urls.length ? report.urls.map((url,i) => <div className="url-intelligence" key={i}><div><strong>{url.domain}</strong><span className="badge muted">{url.status === 'unverified' ? t('unverified') : url.status}</span></div><span>{t('reputation')}: {url.status === 'unverified' ? t('unverified') : url.status}</span>{url.indicators.map((indicator,j) => <p key={j}><Info size={13} />{indicator}</p>)}</div>) : <p>{t('noURL')}</p>}</div></section></div><aside className="report-secondary"><section className="panel"><div className="panel-heading"><h2>{t('recommendations')}</h2><ShieldCheck size={18} className="cyan-icon" /></div><SecurityRecommendations items={report.recommendations} /></section><section className="panel"><div className="panel-heading"><h2>{t('privacySummary')}</h2><LockKeyhole size={16} className="cyan-icon" /></div><div className="privacy-summary">{[report.privacy?.masking_pass_performed ? t('backendPrivacyChecked') : report.privacy?.reviewed ? t(report.privacy.maskedCount ? 'maskedApplied':'noPatterns') : t('unknown'),...(typeof report.privacy?.cloud_processing_used === 'boolean' ? [t(report.privacy.cloud_processing_used ? 'cloudWasUsed' : 'cloudNotUsed')] : []),report.privacy?.screenshotLocal ? t('screenshotLocal') : report.type !== 'screenshot' ? t('notScreenshot') : t('unknown'),t(report.saved ? 'saved':'notSaved')].map((item,i) => <div key={i}><CheckCircle2 size={15} /><span>{item}</span></div>)}</div></section><div className="report-actions"><button className="button primary" disabled={report.saved} onClick={requestSave}><Save size={17} />{t(report.saved ? 'saved':'saveConsent')}</button><button className="button secondary" onClick={download}><Download size={17} />{t('download')}</button></div>{saveError && <div className="notice warning compact-notice" role="alert"><p>{t(saveError)}{saveError === 'reportNeedsRescan' && <> <Link to="/app/scan">{t('newScan')}</Link></>}</p></div>}<p className="inline-note"><Info size={14} />{t('footerNote')}</p></aside></div>{saving && <ConsentModal title={t('saveTitle')} description={t(demo ? 'demoSaveDesc' : storage ? 'saveDesc' : 'enableStorageSaveDesc')} checkbox={t(!demo && !storage ? 'enableStorageSaveCheckbox' : 'saveCheckbox')} onClose={() => setSaving(false)} onConfirm={confirmSave} />}</div>;
}
