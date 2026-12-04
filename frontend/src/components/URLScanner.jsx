import { Link2, Globe, ShieldAlert, FlaskConical, ScanLine } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { parseSafeURL } from '../security/inputValidator';
import { DEMO_URL } from '../utils/constants';

export default function URLScanner({ text, setText, onAnalyse }) {
  const { t } = useTranslation(); const parsed = parseSafeURL(text);
  return <div className="scanner-form"><label htmlFor="url">{t('urlLabel')}</label><div className="input-with-icon"><Link2 size={19} /><input id="url" inputMode="url" autoComplete="off" spellCheck={false} placeholder={t('urlPlaceholder')} maxLength={2048} value={text} onChange={e => setText(e.target.value)} aria-invalid={Boolean(text && !parsed)} /></div>{text && !parsed && <p className="field-error" role="alert">{t('urlInvalid')}</p>}<div className="domain-preview"><div className="domain-icon"><Globe size={30} strokeWidth={1.2} /></div><div><span>{t('domain')}</span><strong>{parsed?.hostname || '—'}</strong></div><div><span>{t('protocol')}</span><strong>{parsed?.protocol.replace(':','').toUpperCase() || '—'}</strong></div><span className="badge muted">{t('unverified')}</span></div><div className="notice warning"><ShieldAlert size={19} /><p>{t('urlWarning')}</p></div><div className="sample-bar"><FlaskConical size={17} /><span>{t('example')}</span><button className="text-button" onClick={() => setText(DEMO_URL)}>{t('loadSample')}</button></div><button className="button primary scan-submit" disabled={!parsed} onClick={onAnalyse}><ScanLine size={18} />{t('analyseURL')}</button></div>;
}
