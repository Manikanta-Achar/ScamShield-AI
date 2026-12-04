import { ShieldCheck, Check, LoaderCircle, Circle } from 'lucide-react';
import { useTranslation } from 'react-i18next';
export default function Loading({ analysis = false, demo = false }) {
  const { t } = useTranslation();
  if (!analysis) return <div className="skeleton-page" role="status" aria-label={t('loading')}><div className="skeleton title" /><div className="skeleton subtitle" /><div className="skeleton-grid">{[0,1,2].map(i => <div key={i} className="skeleton card" />)}</div><span className="sr-only">{t('loading')}</span></div>;
  return <div className="analysis-loading" role="status"><div className="scan-orb"><div /><ShieldCheck size={56} strokeWidth={1.2} /></div><h2>{t('scanning')}</h2><p>{t(demo ? 'demoScanning' : 'scanningNote')}</p><div className="analysis-stages">{['scanPreparing','scanMasking','scanAnalysing','scanURLs','scanEvidence','scanReport'].map((key, index) => <div key={key} className={index < 2 ? 'complete' : index === 2 ? 'active' : ''}>{index < 2 ? <Check size={17} /> : index === 2 ? <LoaderCircle className="spin" size={17} /> : <Circle size={15} />}<span>{t(key)}</span></div>)}</div></div>;
}
