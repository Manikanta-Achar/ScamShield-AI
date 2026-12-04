import { Languages } from 'lucide-react';
import { useTranslation } from 'react-i18next';
export default function LanguageSelector() {
  const { t, i18n } = useTranslation();
  return <label className="language-selector"><Languages size={16} /><select aria-label={t('language')} value={i18n.language} onChange={e => i18n.changeLanguage(e.target.value)}><option value="en">EN</option><option value="kn">ಕನ್ನಡ</option></select></label>;
}
