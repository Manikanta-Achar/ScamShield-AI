import { useState } from 'react';
import { ClipboardPaste, Eraser, FlaskConical, ScanLine } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useUI } from '../context/UIContext';
import { SAMPLE_TYPES, SAMPLE_LABELS } from '../utils/constants';

export default function TextScanner({ text, setText, language, setLanguage, onSample, onAnalyse }) {
  const { t } = useTranslation(); const { notify } = useUI(); const [sample, setSample] = useState('bank');
  const paste = async () => { try { setText((await navigator.clipboard.readText()).slice(0,10000)); } catch { notify(t('pasteError'),'error'); } };
  return <div className="scanner-form"><div className="field-heading"><label htmlFor="message">{t('pasteMessage')}</label><div className="input-tools"><button type="button" onClick={paste}><ClipboardPaste size={14} />{t('paste')}</button><button type="button" disabled={!text} onClick={() => setText('')}><Eraser size={14} />{t('clear')}</button></div></div><textarea id="message" className="message-input" placeholder={t('messagePlaceholder')} maxLength={10000} value={text} onChange={e => setText(e.target.value)} /><div className="editor-bottom"><span>{t('characters', { count: text.length })}</span><label>{t('contentLanguage')}<select value={language} onChange={e => setLanguage(e.target.value)}><option value="en">English</option><option value="kn">ಕನ್ನಡ</option></select></label></div><div className="sample-bar"><FlaskConical size={17} /><select aria-label={t('sampleType')} value={sample} onChange={e => setSample(e.target.value)}>{SAMPLE_TYPES.map(key => <option key={key} value={key}>{t(SAMPLE_LABELS[key])}</option>)}</select><button className="text-button" onClick={() => onSample(sample)}>{t('loadSample')}</button></div><button className="button primary scan-submit" disabled={!text.trim()} onClick={onAnalyse}><ScanLine size={18} />{t('analyseMessage')}</button></div>;
}
