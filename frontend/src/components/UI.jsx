import { Component, useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ShieldCheck, X, Moon, Sun, ScanLine, AlertCircle } from 'lucide-react';
import { motion, useReducedMotion } from 'framer-motion';
import { useUI } from '../context/UIContext';

export function Logo({ compact = false }) {
  const { t } = useTranslation();
  return <Link className="logo" to="/" aria-label="ScamShield AI"><span className="logo-symbol"><ShieldCheck size={25} strokeWidth={1.8} /></span>{!compact && <span>ScamShield<span className="logo-ai"> AI</span><small>{t('brandTag')}</small></span>}</Link>;
}
export function ThemeToggle() {
  const { t } = useTranslation(); const { theme, toggleTheme } = useUI();
  return <button className="icon-button theme-toggle" onClick={toggleTheme} aria-label={t('theme')}>{theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}</button>;
}
export function PageHeader({ title, description, children, eyebrow }) {
  return <div className="page-heading"><div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1>{description && <p>{description}</p>}</div>{children}</div>;
}
export function Reveal({ children, className = '', delay = 0 }) {
  const reduced = useReducedMotion();
  return <motion.div className={className} initial={reduced ? false : { opacity: 0, y: 18 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.08 }} transition={{ duration: .55, delay }}>{children}</motion.div>;
}
export function EmptyState({ title, description, children, icon: Icon = ScanLine }) {
  return <div className="empty-state"><div className="empty-art"><span /><Icon size={32} strokeWidth={1.3} /></div><h3>{title}</h3>{description && <p>{description}</p>}{children}</div>;
}
export function ErrorNotice({ onRetry }) {
  const { t } = useTranslation();
  return <div className="notice danger" role="alert"><AlertCircle size={20} /><span>{t('apiUnavailable')}</span>{onRetry && <button className="text-button" onClick={onRetry}>{t('retry')}</button>}</div>;
}
export function Modal({ title, children, onClose, wide = false }) {
  const { t } = useTranslation(); const ref = useRef(null);
  useEffect(() => {
    const previous = document.activeElement;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    ref.current?.focus();
    function key(event) {
      if (event.key === 'Escape') onClose();
      if (event.key !== 'Tab') return;
      const nodes = ref.current?.querySelectorAll('button:not(:disabled),a[href],input:not(:disabled),textarea:not(:disabled),select:not(:disabled),[tabindex="0"]');
      if (!nodes?.length) return;
      const first = nodes[0], last = nodes[nodes.length - 1];
      if (event.shiftKey && (document.activeElement === first || document.activeElement === ref.current)) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && (document.activeElement === last || document.activeElement === ref.current)) { event.preventDefault(); first.focus(); }
    }
    document.addEventListener('keydown', key);
    return () => { document.body.style.overflow = overflow; document.removeEventListener('keydown', key); previous?.focus(); };
  }, [onClose]);
  return createPortal(<div className="modal-backdrop" onMouseDown={event => { if (event.target === event.currentTarget) onClose(); }}><section className={`modal ${wide ? 'modal-wide' : ''}`} role="dialog" aria-modal="true" aria-labelledby="modal-title" tabIndex={-1} ref={ref}><div className="modal-heading"><h2 id="modal-title">{title}</h2><button className="icon-button" aria-label={t('close')} onClick={onClose}><X size={20} /></button></div>{children}</section></div>, document.body);
}
export class ErrorBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? <BoundaryFallback /> : this.props.children; }
}
function BoundaryFallback() {
  const { t } = useTranslation();
  return <main className="crash"><ShieldCheck size={44} /><h1>{t('crashTitle')}</h1><p>{t('crashDesc')}</p><button className="button primary" onClick={() => window.location.reload()}>{t('reload')}</button></main>;
}
