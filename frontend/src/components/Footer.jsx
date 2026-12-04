import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Logo } from './UI';
export default function Footer() {
  const { t } = useTranslation();
  return <footer className="site-footer"><div className="container"><div className="footer-top"><Logo /><div><Link to="/safety-guide">{t('safetyGuide')}</Link><Link to="/privacy">{t('privacyPolicy')}</Link><a href="https://cybercrime.gov.in/" target="_blank" rel="noopener noreferrer">{t('reportCybercrime')}</a></div></div><div className="footer-bottom"><p>{t('footerNote')}</p><span>© {new Date().getFullYear()} ScamShield AI</span></div></div></footer>;
}
