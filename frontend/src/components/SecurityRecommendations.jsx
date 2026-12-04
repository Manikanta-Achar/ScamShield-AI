import { CheckCircle2, ExternalLink } from 'lucide-react';
import { useTranslation } from 'react-i18next';
export default function SecurityRecommendations({ items = [] }) {
  const { t } = useTranslation();
  return <div className="recommendation-list">{(items.length ? items : [1,2,3,4,5].map(n => t(`rec${n}`))).map((item,i) => <div key={i}><CheckCircle2 size={17} /><p>{item}</p></div>)}<a className="text-button" href="https://cybercrime.gov.in/" target="_blank" rel="noopener noreferrer">{t('reportCybercrime')}<ExternalLink size={14} /></a></div>;
}
