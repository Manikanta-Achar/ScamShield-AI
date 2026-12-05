import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { UserRound, ShieldCheck, Mail, FlaskConical } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { authService } from '../services/authService';
import { PageHeader, ErrorNotice } from '../components/UI';
import Loading from '../components/Loading';
import ProfileEditor from '../components/ProfileEditor';

export default function Profile() {
  const { t } = useTranslation(); const { user,demo } = useAuth(); const [profile,setProfile] = useState(user), [loading,setLoading] = useState(!demo), [error,setError] = useState(false);
  useEffect(() => { if (demo) return; let active = true; authService.profile().then(data => { if(active) setProfile(data); }).catch(() => { if(active) setError(true); }).finally(() => { if(active) setLoading(false); }); return () => { active = false; }; },[demo]);
  return <div className="page-enter"><PageHeader title={t('profileTitle')} description={t('profileDesc')} eyebrow={t('profile')} />{error && <ErrorNotice />}{loading ? <Loading /> : <section className="panel profile-card"><div className="profile-card-top"><span className="profile-large-avatar"><UserRound size={32} strokeWidth={1.4} /></span><div><h2>{demo ? t('demoUser'):profile?.name || profile?.full_name || t('notProvided')}</h2><span className="badge muted">{demo && <FlaskConical size={12} />}{t(demo ? 'demo':'cookieSession')}</span></div></div>{demo && <div className="notice compact-notice">{t('demoProfile')}</div>}<dl className="profile-details">{[['name',UserRound,demo ? t('demoUser'):profile?.name || profile?.full_name],['email',Mail,demo ? '—':profile?.email],['accountID',ShieldCheck,demo ? '—':profile?.id],['sessionType',ShieldCheck,t(demo ? 'demo':'cookieSession')]].map(([key,Icon,value]) => <div key={key}><dt><Icon size={16} />{t(key)}</dt><dd>{value || t('notProvided')}</dd></div>)}</dl>{!demo && !error && <ProfileEditor profile={profile} onSaved={setProfile} />}<div className="profile-actions"><Link className="button secondary" to="/app/privacy">{t('privacyCenter')}</Link>{demo && <Link className="button primary" to="/login">{t('connectAccount')}</Link>}</div></section>}</div>;
}
