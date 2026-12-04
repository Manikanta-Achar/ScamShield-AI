import { ShieldAlert, ShieldCheck, ShieldQuestion } from 'lucide-react';
import { useTranslation } from 'react-i18next';
export default function RiskIndicator({ risk = 'unknown', large = false, score = null }) {
  const { t } = useTranslation(); const Icon = risk === 'low' ? ShieldCheck : risk === 'unknown' ? ShieldQuestion : ShieldAlert;
  return <div className={`risk-indicator risk-${risk} ${large ? 'risk-large' : ''}`}><span className="risk-icon"><Icon size={large ? 38 : 18} strokeWidth={1.6} /></span><div>{large && <small>{t('riskLevel')}</small>}<strong>{t(risk)}</strong>{large && score !== null && <p>{t('riskScore')}: {score}</p>}</div></div>;
}
