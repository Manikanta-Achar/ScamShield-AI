import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { useUI } from '../context/UIContext';
import { apiError } from '../services/api';

export default function ProfileEditor({ profile, onSaved }) {
  const { t, i18n } = useTranslation();
  const { updateProfile } = useAuth();
  const { notify } = useUI();
  const [name, setName] = useState(profile?.name || '');
  const [language, setLanguage] = useState(profile?.preferred_language || 'en');
  const [busy, setBusy] = useState(false);
  useEffect(() => { setName(profile?.name || ''); setLanguage(profile?.preferred_language || 'en'); }, [profile?.id, profile?.name, profile?.preferred_language]);
  const submit = async event => {
    event.preventDefault();
    const clean = name.trim();
    if (clean.length < 2 || clean.length > 100 || /[\u0000-\u001f\u007f]/.test(clean)) return notify(t('profileInvalid'), 'error');
    setBusy(true);
    try {
      const updated = await updateProfile({ name: clean, preferred_language: language });
      onSaved(updated);
      await i18n.changeLanguage(updated.preferred_language);
      notify(t('profileSaved'));
    } catch (error) { notify(t(apiError(error)), 'error'); }
    finally { setBusy(false); }
  };
  return <form className="profile-editor" onSubmit={submit}>
    <h3>{t('editProfile')}</h3>
    <label htmlFor="profile-name">{t('name')}</label>
    <input id="profile-name" name="name" autoComplete="name" minLength={2} maxLength={100} required disabled={busy} value={name} onChange={event => setName(event.target.value)} />
    <label htmlFor="profile-language">{t('profileLanguage')}</label>
    <select id="profile-language" disabled={busy} value={language} onChange={event => setLanguage(event.target.value)}><option value="en">English</option><option value="kn">ಕನ್ನಡ</option></select>
    <button className="button primary small" disabled={busy || !profile?.id} type="submit">{t(busy ? 'loading' : 'saveProfile')}</button>
  </form>;
}
