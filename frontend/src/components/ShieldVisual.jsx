import { ShieldCheck, LockKeyhole, Fingerprint, ScanLine, Check } from 'lucide-react';
import { useTranslation } from 'react-i18next';

export default function ShieldVisual({ compact = false }) {
  const { t } = useTranslation();
  return <div className={`shield-visual ${compact ? 'compact' : ''}`} aria-hidden="true">
    <div className="shield-aura" /><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit orbit-three" />
    <div className="crosshair h" /><div className="crosshair v" />
    <svg className="hero-shield" viewBox="0 0 280 330" fill="none">
      <defs><linearGradient id="shieldFill" x1="30" y1="20" x2="230" y2="300" gradientUnits="userSpaceOnUse"><stop stopColor="#173346" /><stop offset=".5" stopColor="#0a1929" /><stop offset="1" stopColor="#143d4d" /></linearGradient><linearGradient id="shieldStroke" x1="50" y1="0" x2="250" y2="280"><stop stopColor="#8cefff" /><stop offset=".45" stopColor="#00d9ff" /><stop offset="1" stopColor="#236b9a" /></linearGradient><filter id="shieldGlow"><feGaussianBlur stdDeviation="6" /></filter><pattern id="shieldGrid" width="15" height="15" patternUnits="userSpaceOnUse"><path d="M 15 0 L 0 0 0 15" stroke="#50dcff" strokeOpacity=".065" /></pattern></defs>
      <path d="M140 15 251 62v96c0 80-111 151-111 151S29 238 29 158V62L140 15Z" fill="#00d9ff" opacity=".22" filter="url(#shieldGlow)" />
      <path d="M140 15 251 62v96c0 80-111 151-111 151S29 238 29 158V62L140 15Z" fill="url(#shieldFill)" stroke="url(#shieldStroke)" strokeWidth="2" />
      <path d="m140 32 96 41v86c0 65-96 131-96 131S44 224 44 159V73l96-41Z" fill="url(#shieldGrid)" stroke="#77e8ff" strokeOpacity=".2" />
      <path d="m140 55 75 32v69c0 49-75 105-75 105s-75-56-75-105V87l75-32Z" stroke="#00d9ff" strokeOpacity=".1" />
      <path d="m103 155 27 27 49-56" stroke="#00d9ff" strokeWidth="12" strokeLinecap="round" strokeLinejoin="round" opacity=".2" filter="url(#shieldGlow)" />
      <path d="m103 155 27 27 49-56" stroke="#81edff" strokeWidth="9" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="140" cy="40" r="3" fill="#8cefff" /><path d="M61 83v57m158-57v57" stroke="#00d9ff" strokeOpacity=".45" />
    </svg>
    <div className="orbit-icon top"><Fingerprint size={24} /></div><div className="orbit-icon right"><LockKeyhole size={23} /></div><div className="orbit-icon bottom"><ScanLine size={23} /></div>
    <span className="particle p1" /><span className="particle p2" /><span className="particle p3" /><span className="particle p4" />
    {!compact && <><div className="shield-float float-safe"><span className="float-icon"><ShieldCheck size={17} /></span><span>{t('localPrivacy')}<small>{t('brandTag')}</small></span><Check size={14} /></div><div className="shield-float float-risk"><span className="float-icon warning"><ScanLine size={17} /></span><span>{t('threatDetected')}<small>{t('example')}</small></span></div></>}
  </div>;
}
