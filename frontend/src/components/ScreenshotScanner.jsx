import { useEffect, useRef, useState } from 'react';
import { UploadCloud, Image, X, ScanLine, FileText, LockKeyhole } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { validImage } from '../security/inputValidator';
import { extractImageText } from '../utils/ocrExtractor';
import { useUI } from '../context/UIContext';

export default function ScreenshotScanner({ text, setText, language, setLanguage, onAnalyse, onConfidence }) {
  const { t } = useTranslation(); const { notify } = useUI();
  const [file,setFile] = useState(null), [preview,setPreview] = useState(''), [busy,setBusy] = useState(false), [progress,setProgress] = useState(0), [drag,setDrag] = useState(false);
  const input = useRef(null), worker = useRef(null), mounted = useRef(true);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; worker.current?.terminate(); }; }, []);
  useEffect(() => { if (!file) { setPreview(''); return; } const url = URL.createObjectURL(file); setPreview(url); return () => URL.revokeObjectURL(url); },[file]);
  const choose = selected => { if (!validImage(selected)) return notify(t('imageInvalid'),'error'); setFile(selected); setText(''); onConfidence?.(null); setProgress(0); };
  const extract = async () => {
    if (!file) return;
    setBusy(true); setProgress(0);
    try { const result = await extractImageText(file,language,p => { if (mounted.current) setProgress(p); }, value => { worker.current = value; if (!mounted.current) value?.terminate(); }, value => { if (mounted.current) onConfidence?.(value); }); if (mounted.current) { setText(result.slice(0,10000)); if (!result.trim()) notify(t('ocrEmpty'),'error'); } }
    catch { if (mounted.current) notify(t('ocrError'),'error'); }
    finally { if (mounted.current) setBusy(false); }
  };
  return <div className="scanner-form"><input ref={input} type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" tabIndex={-1} onChange={e => { if (e.target.files[0]) choose(e.target.files[0]); e.target.value = ''; }} />{!file ? <button className={`upload-zone ${drag ? 'dragging' : ''}`} onClick={() => input.current.click()} onDragOver={e => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={e => { e.preventDefault(); setDrag(false); if (e.dataTransfer.files[0]) choose(e.dataTransfer.files[0]); }}><span className="upload-icon"><UploadCloud size={32} strokeWidth={1.5} /></span><strong>{t('uploadTitle')}</strong><span>{t('uploadDesc')}</span><small>{t('uploadFormats')}</small><span className="button secondary small"><Image size={15} />{t('chooseFile')}</span></button> : <div className="image-preview"><img src={preview} alt={t('screenshotScanner')} /><button className="icon-button" disabled={busy} aria-label={t('clear')} onClick={() => { setFile(null); setText(''); onConfidence?.(null); }}><X size={18} /></button><span>{file.name} · {(file.size/1024/1024).toFixed(2)} MB</span></div>}<div className="ocr-options"><label>{t('contentLanguage')}<select value={language} onChange={e => setLanguage(e.target.value)} disabled={busy}><option value="en">English</option><option value="kn">ಕನ್ನಡ</option></select></label><button className="button secondary small" disabled={!file || busy} onClick={extract}><FileText size={16} />{t(busy ? 'extracting' : 'extractText',{progress})}</button></div>{busy && <progress className="ocr-progress" value={progress} max="100" aria-label={t('extractText')} />}<label htmlFor="extracted">{t('extractedText')}</label><textarea id="extracted" rows={5} maxLength={10000} value={text} onChange={e => { setText(e.target.value); onConfidence?.(null); }} disabled={busy} placeholder={t('messagePlaceholder')} /><p className="inline-note"><LockKeyhole size={14} />{t('ocrNotice')}</p><button className="button primary scan-submit" disabled={!text.trim() || busy} onClick={onAnalyse}><ScanLine size={18} />{t('analyseExtracted')}</button></div>;
}
