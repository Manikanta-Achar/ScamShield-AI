import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Menu, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Logo, ThemeToggle } from './UI';
import LanguageSelector from './LanguageSelector';
import { useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { t } = useTranslation(); const { startDemo, user, demo } = useAuth(); const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const start = () => { startDemo(); setOpen(false); navigate('/app/scan'); };
  return <header className="site-header"><div className="container nav-inner"><Logo /><nav aria-label={t('menu')} className={`site-nav ${open ? 'open' : ''}`}>
    {[[ '/', 'home'], ['/#features','features'], ['/#how-it-works','howItWorks'], ['/safety-guide','safetyGuide'], ['/#about','about']].map(([to,label]) => <Link key={label} to={to} onClick={() => setOpen(false)}>{t(label)}</Link>)}
    <div className="mobile-nav-actions"><button className="button primary" onClick={start}>{t('getStarted')}</button></div>
  </nav><div className="nav-actions"><LanguageSelector /><ThemeToggle /><span className="nav-divider" /><Link className="login-link" to={user || demo ? '/app' : '/login'}>{t(user || demo ? 'overview' : 'login')}</Link><button className="button primary small nav-start" onClick={start}>{t('getStarted')}</button><button className="icon-button mobile-menu" aria-label={t(open ? 'close' : 'menu')} aria-expanded={open} onClick={() => setOpen(!open)}>{open ? <X size={21} /> : <Menu size={21} />}</button></div></div></header>;
}
