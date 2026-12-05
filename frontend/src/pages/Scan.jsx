import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { MessageSquareText, Link2, Image, ShieldCheck, LockKeyhole, FileSearch, Info, ScanLine } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { useUI } from '../context/UIContext';
import { useReports } from '../context/ReportContext';
import { PageHeader } from '../components/UI';
import TextScanner from '../components/TextScanner';
import URLScanner from '../components/URLScanner';
import ScreenshotScanner from '../components/ScreenshotScanner';
import PrivacyPreview from '../components/PrivacyPreview';
import Loading from '../components/Loading';
import { maskSensitiveData } from '../security/dataMasking';
import { validText, parseSafeURL } from '../security/inputValidator';
import { scanService } from '../services/scanService';
import { normalizeReport } from '../services/reportService';
import { apiError } from '../services/api';
import { DEMO_URL, SAMPLE_TYPES, SAMPLE_KEYS, exampleReport } from '../utils/constants';

const tabs = [['text','textScanner',MessageSquareText],['url','urlScanner',Link2],['screenshot','screenshotScanner',Image]];
export default function Scan() {
  const { t, i18n } = useTranslation(); const { type: routeType } = useParams(); const type = ['url','screenshot'].includes(routeType) ? routeType : 'text'; const navigate = useNavigate();
  const { demo } = useAuth(); const { cloud, notify } = useUI(); const { add } = useReports();
  const [text,setText] = useState(''), [language,setLanguage] = useState(i18n.language), [preview,setPreview] = useState(null), [busy,setBusy] = useState(false);
  const [ocrConfidence, setOcrConfidence] = useState(null);
  const controller = useRef(null), mounted = useRef(true);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; controller.current?.abort(); }; },[]);
  useEffect(() => { setText(''); setPreview(null); setOcrConfidence(null); },[type]);
  const loadSample = sample => setText(t(SAMPLE_KEYS[sample],{lng:language}));
  const review = () => {
    if (type === 'url' ? !parseSafeURL(text) : !validText(text)) return notify(t(type === 'url' ? 'urlInvalid' : 'textRequired'),'error');
    setPreview(maskSensitiveData(text));
  };
  const analyse = async (approved,count) => {
    const final = maskSensitiveData(approved);
    if (type === 'url' ? !parseSafeURL(final.text) : !validText(final.text)) return notify(t(type === 'url' ? 'urlInvalid' : 'textRequired'),'error');
    let sample;
    if (demo) {
      sample = type === 'url' && final.text === maskSensitiveData(DEMO_URL).text ? 'bank' : SAMPLE_TYPES.find(key => maskSensitiveData(t(SAMPLE_KEYS[key],{lng:language})).text === final.text);
      if (!sample) return notify(t('demoSampleOnly'),'error');
    }
    setPreview(null); setText(''); setBusy(true);
    const privacy = { maskedCount: count + final.count, screenshotLocal: type === 'screenshot', reviewed: true };
    try {
      let report;
      if (demo) report = exampleReport(sample,key => t(key,{lng:language}),final.text,language,type,privacy);
      else {
        controller.current = new AbortController();
        const response = await scanService.analyse({ type, text: final.text, language, signal: controller.current.signal, ocrConfidence, cloudConsent: cloud });
        report = normalizeReport(response,{text:final.text,language,type,privacy});
      }
      if (mounted.current) { add(report); navigate(`/app/reports/${report.id}`); }
    } catch(e) { if (mounted.current && e.code !== 'ERR_CANCELED') notify(t(apiError(e)),'error'); }
    finally { if (mounted.current) setBusy(false); }
  };
  if (busy) return <Loading analysis demo={demo} />;
  return <div className="page-enter"><PageHeader title={t('scanTitle')} description={t('scanSubtitle')} eyebrow={t('brandTag')} /><div className="scan-layout"><section className="panel scanner-panel"><div className="scanner-tabs" role="tablist" aria-label={t('newScan')}>{tabs.map(([key,label,Icon],index) => <button key={key} role="tab" aria-selected={type === key} aria-controls="scanner-content" id={`tab-${key}`} tabIndex={type === key ? 0 : -1} onKeyDown={e => { if (['ArrowLeft','ArrowRight'].includes(e.key)) { e.preventDefault(); const next = tabs[(index + (e.key === 'ArrowRight' ? 1 : 2)) % 3][0]; navigate(`/app/scan/${next}`); setTimeout(() => document.getElementById(`tab-${next}`)?.focus(),0); } }} onClick={() => navigate(`/app/scan/${key}`)}><Icon size={18} /><span>{t(label)}</span></button>)}</div><div id="scanner-content" role="tabpanel" aria-labelledby={`tab-${type}`}>{type === 'text' ? <TextScanner text={text} setText={setText} language={language} setLanguage={setLanguage} onSample={loadSample} onAnalyse={review} /> : type === 'url' ? <URLScanner text={text} setText={setText} onAnalyse={review} /> : <ScreenshotScanner onConfidence={setOcrConfidence} text={text} setText={setText} language={language} setLanguage={setLanguage} onAnalyse={review} />}</div><div className="scanner-footnote"><LockKeyhole size={13} />{t('privacyNote')}</div></section><aside className="scan-aside"><p className="eyebrow">{t('beforeScan')}</p>{[ShieldCheck,FileSearch,Info].map((Icon,i) => <div className="scan-tip" key={i}><span><Icon size={21} strokeWidth={1.5} /></span><h3>{t(`scanTip${i+1}`)}</h3><p>{t(`scanTip${i+1}Desc`)}</p></div>)}<div className="scan-aside-brand"><ScanLine size={23} /><span>{t('brandTag')}</span></div></aside></div>{preview && <PrivacyPreview cloud={cloud} original={text} initial={preview} demo={demo} onClose={() => setPreview(null)} onConfirm={analyse} />}</div>;
}
