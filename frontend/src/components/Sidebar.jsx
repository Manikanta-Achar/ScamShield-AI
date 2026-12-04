import { useEffect, useRef, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate, Link } from 'react-router-dom';
import { LayoutDashboard, ScanLine, MessageSquareText, Link2, Image, History, BookOpen, ShieldCheck, UserRound, LogOut, PanelLeftClose, Menu, X, FlaskConical, ChevronDown } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { useUI } from '../context/UIContext';
import { apiError } from '../services/api';
import { Logo, ThemeToggle } from './UI';
import LanguageSelector from './LanguageSelector';

const links = [['/app','overview',LayoutDashboard],['/app/scan','newScan',ScanLine],['/app/scan/text','textScanner',MessageSquareText],['/app/scan/url','urlScanner',Link2],['/app/scan/screenshot','screenshotScanner',Image],['/app/history','history',History]];
const resources = [['/app/safety','safetyGuide',BookOpen],['/app/privacy','privacyCenter',ShieldCheck],['/app/profile','profile',UserRound]];
export default function AppLayout() {
  const { t } = useTranslation(); const { user, demo, logout } = useAuth(); const { notify } = useUI(); const navigate = useNavigate(); const location = useLocation();
  const [collapsed, setCollapsed] = useState(false), [open, setOpen] = useState(false), [profileOpen, setProfileOpen] = useState(false);
  const sidebar = useRef(null);
  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement, overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden'; sidebar.current?.focus();
    const trap = event => {
      if (event.key !== 'Tab') return;
      const nodes = [...sidebar.current.querySelectorAll('a,button')].filter(node => node.getClientRects().length);
      const first = nodes[0], last = nodes[nodes.length-1];
      if (event.shiftKey && (document.activeElement === first || document.activeElement === sidebar.current)) { event.preventDefault(); last?.focus(); }
      else if (!event.shiftKey && (document.activeElement === last || document.activeElement === sidebar.current)) { event.preventDefault(); first?.focus(); }
    };
    document.addEventListener('keydown',trap);
    return () => { document.body.style.overflow = overflow; document.removeEventListener('keydown',trap); previous?.focus(); };
  },[open]);
  useEffect(() => { setOpen(false); setProfileOpen(false); }, [location.pathname]);
  useEffect(() => { const escape = e => { if (e.key === 'Escape') { setOpen(false); setProfileOpen(false); } }; document.addEventListener('keydown', escape); return () => document.removeEventListener('keydown', escape); }, []);
  const signOut = async () => { try { await logout(); navigate('/'); } catch(e) { notify(t(apiError(e)), 'error'); } };
  const title = [...links, ...resources].find(([path]) => path === location.pathname)?.[1] || 'report';
  const name = demo ? t('demoUser') : user?.name || user?.full_name || user?.email || '';
  function navItems(items) { return items.map(([to,key,Icon]) => <NavLink end key={to} to={to} title={collapsed ? t(key) : undefined}><Icon size={19} strokeWidth={1.7} /><span>{t(key)}</span>{key === 'newScan' && <kbd aria-hidden="true">+</kbd>}</NavLink>); }
  return <div className={`app-shell ${collapsed ? 'is-collapsed' : ''}`}>
    {open && <button className="sidebar-overlay" aria-label={t('close')} onClick={() => setOpen(false)} />}
    <aside ref={sidebar} tabIndex={-1} aria-label={t('menu')} className={`sidebar ${open ? 'mobile-open' : ''}`}><div className="sidebar-brand"><Logo compact={collapsed} /><button className="icon-button sidebar-mobile-close" onClick={() => setOpen(false)} aria-label={t('close')}><X size={20} /></button></div><div className="sidebar-content"><p className="nav-label">{t('workspace')}</p><nav>{navItems(links)}</nav><p className="nav-label resource-label">{t('resources')}</p><nav>{navItems(resources)}</nav></div><div className="sidebar-foot"><div className="privacy-mini"><ShieldCheck size={21} /><div><strong>{t('localPrivacy')}</strong><small>{t('brandTag')}</small></div></div><button className="sidebar-logout" onClick={signOut}><LogOut size={18} /><span>{t(demo ? 'exitDemo' : 'logout')}</span></button><button className="sidebar-collapse" aria-label={t('collapse')} onClick={() => setCollapsed(!collapsed)}><PanelLeftClose size={18} /><span>{t('collapse')}</span></button></div></aside>
    <div className="app-body" inert={open ? true : undefined}><header className="app-topbar"><div className="topbar-title"><button className="icon-button mobile-menu" aria-label={t('menu')} onClick={() => setOpen(true)}><Menu size={21} /></button><span>ScamShield AI <span className="breadcrumb-slash">/</span> <strong>{t(title)}</strong></span></div><div className="topbar-actions">{demo && <span className="badge demo-badge"><FlaskConical size={13} />{t('demo')}</span>}<LanguageSelector /><ThemeToggle /><div className="profile-menu-wrap"><button className="profile-button" aria-label={t('profile')} aria-expanded={profileOpen} onClick={() => setProfileOpen(!profileOpen)}><span className="avatar">{name[0]?.toUpperCase() || 'S'}</span><ChevronDown size={14} /></button>{profileOpen && <div className="profile-menu"><strong>{name}</strong><Link to="/app/profile">{t('profile')}</Link>{demo && <Link to="/login">{t('connectAccount')}</Link>}<button onClick={signOut}>{t(demo ? 'exitDemo' : 'logout')}</button></div>}</div></div></header>
      {demo && <div className="demo-banner"><FlaskConical size={16} /><span>{t('demoNotice')}</span><Link to="/login">{t('connectAccount')}</Link></div>}
      <main id="main-content" className="workspace-main"><Outlet /></main><div className="app-footer"><ShieldCheck size={13} /><span>{t('brandTag')}</span><Link to="/app/privacy">{t('privacyCenter')}</Link></div>
    </div>
  </div>;
}
