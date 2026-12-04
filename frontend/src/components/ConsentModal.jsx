import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Modal } from './UI';
export default function ConsentModal({ title, description, checkbox, onConfirm, onClose, destructive = false, requireText = false }) {
  const { t } = useTranslation(); const [checked,setChecked] = useState(!checkbox), [value,setValue] = useState(''), [busy,setBusy] = useState(false);
  const submit = async () => { setBusy(true); try { await onConfirm(); } finally { setBusy(false); } };
  return <Modal title={title} onClose={busy ? () => {} : onClose}><p className="modal-description">{description}</p>{checkbox && <label className="checkbox-row"><input type="checkbox" checked={checked} onChange={e => setChecked(e.target.checked)} /><span>{checkbox}</span></label>}{requireText && <label>{t('deleteAccountConfirm')}<input value={value} onChange={e => setValue(e.target.value)} autoComplete="off" /></label>}<div className="modal-actions"><button className="button secondary" disabled={busy} onClick={onClose}>{t('cancel')}</button><button className={`button ${destructive ? 'danger-button' : 'primary'}`} disabled={busy || !checked || (requireText && value !== 'DELETE')} onClick={submit}>{t(busy ? 'loading' : destructive ? 'delete' : 'save')}</button></div></Modal>;
}
