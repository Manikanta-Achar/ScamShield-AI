import { useState } from 'react';
import { ShieldCheck, LockKeyhole, ScanLine, Eye, RefreshCw } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Modal } from './UI';
import { maskSensitiveData } from '../security/dataMasking';

export default function PrivacyPreview({ original, initial, demo, cloud = true, onClose, onConfirm }) {
  const { t } = useTranslation(); const [text,setText] = useState(initial.text), [count,setCount] = useState(initial.count), [consent,setConsent] = useState(false);
  const remask = () => { const masked = maskSensitiveData(text); setText(masked.text); setCount(value => value + masked.count); setConsent(false); };
  const tokens = [...new Set(text.match(/\[[A-Z_]+\]/g) || [])];
  return <Modal title={t('privacyReview')} wide onClose={onClose}><div className="privacy-modal-intro"><span className="privacy-modal-icon"><ShieldCheck size={27} /></span><p>{t(!demo && !cloud ? 'localReviewDesc' : 'privacyReviewDesc')}</p></div><div className="privacy-count"><LockKeyhole size={16} />{t('sensitiveCount',{count})}</div><div className="privacy-compare"><div><label><Eye size={14} />{t('originalLocal')}</label><pre className="original-preview">{original}</pre></div><div><label htmlFor="sanitized"><LockKeyhole size={14} />{t('sanitized')}</label><textarea id="sanitized" rows={8} maxLength={10000} value={text} onChange={e => { setText(e.target.value); setConsent(false); }} /></div></div>{tokens.length > 0 && <div className="masked-tokens">{tokens.map(token => <mark key={token}>{token}</mark>)}</div>}<button className="text-button remask" onClick={remask}><RefreshCw size={14} />{t('maskAgain')}</button><p className="notice warning compact-notice">{t('privacyNote')}</p><label className="checkbox-row"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /><span>{t(demo ? 'demoPrivacyConsent' : cloud ? 'privacyConsent' : 'localPrivacyConsent')}</span></label><div className="modal-actions"><button className="button secondary" onClick={onClose}>{t('cancel')}</button><button className="button primary" disabled={!consent || !text.trim()} onClick={() => onConfirm(text,count)}><ScanLine size={17} />{t('confirmAnalyse')}</button></div></Modal>;
}
