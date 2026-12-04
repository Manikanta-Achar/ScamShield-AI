import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import en from '../locales/en.json';
import kn from '../locales/kn.json';

export function readPreference(key, fallback) {
  try { return localStorage.getItem(`scamshield-${key}`) ?? fallback; } catch { return fallback; }
}
export function writePreference(key, value) {
  try { localStorage.setItem(`scamshield-${key}`, String(value)); } catch { /* Browser storage is optional. */ }
}
const language = readPreference('language', 'en');
i18n.use(initReactI18next).init({ resources: { en: { translation: en }, kn: { translation: kn } }, lng: ['en', 'kn'].includes(language) ? language : 'en', fallbackLng: 'en', interpolation: { escapeValue: false } });
i18n.on('languageChanged', lng => { document.documentElement.lang = lng; writePreference('language', lng); });
document.documentElement.lang = i18n.language;
export default i18n;
