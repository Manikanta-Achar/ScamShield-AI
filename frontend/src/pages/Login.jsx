import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Mail, LockKeyhole, UserRound, ShieldCheck, FlaskConical, LoaderCircle, Check } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Logo, ThemeToggle } from '../components/UI';
import LanguageSelector from '../components/LanguageSelector';
import ShieldVisual from '../components/ShieldVisual';
import { useAuth } from '../context/AuthContext';
import { useUI } from '../context/UIContext';
import { authService } from '../services/authService';
import { apiError, isConfigured } from '../services/api';
import { validEmail, passwordStrength } from '../security/inputValidator';

export function AuthForm({ registration = false }) {
  const { t } = useTranslation(); const { login,startDemo } = useAuth(); const { notify } = useUI(); const navigate = useNavigate(); const location = useLocation();
  const [name,setName] = useState(''), [email,setEmail] = useState(''), [password,setPassword] = useState(''), [confirmation,setConfirmation] = useState(''), [show,setShow] = useState(false), [busy,setBusy] = useState(false), [error,setError] = useState('');
  const strength = passwordStrength(password);
  const submit = async e => {
    e.preventDefault(); setError('');
    if (!validEmail(email) || !password || (registration && (name.trim().length < 2 || strength < 5 || confirmation !== password))) return setError(t(registration ? 'authValidation' : 'loginValidation'));
    setBusy(true);
    try {
      if (registration) { await authService.register({name:name.trim(),email:email.trim(),password}); notify(t('registered')); navigate('/login'); }
      else { await login({email:email.trim(),password}); const from = location.state?.from; navigate(typeof from === 'string' && from.startsWith('/app') ? from : '/app',{replace:true}); }
    } catch(e) { setError(t(apiError(e))); }
    finally { setBusy(false); setPassword(''); setConfirmation(''); }
  };
  return <div className="auth-page"><aside className="auth-brand-panel"><Logo /><div className="auth-illustration"><ShieldVisual compact /><h2>{t('authTitle')}</h2><p>{t('authDesc')}</p><div>{['localPrivacy','bilingual','brandTag'].map(key => <span key={key}><Check size={14} />{t(key)}</span>)}</div></div><small>{t('footerNote')}</small></aside><div className="auth-form-panel"><div className="auth-top-controls"><Link to="/" className="text-button">{t('home')}</Link><LanguageSelector /><ThemeToggle /></div><main id="main-content" className="auth-form-wrap"><span className="auth-heading-icon"><ShieldCheck size={25} /></span><h1>{t(registration ? 'registerTitle' : 'loginTitle')}</h1><p>{t(registration ? 'registerDesc' : 'loginDesc')}</p>{!isConfigured && <div className="notice compact-notice">{t('apiNotConfigured')}</div>}<form noValidate onSubmit={submit}>
      {registration && <label htmlFor="name">{t('name')}<div className="input-with-icon"><UserRound size={17} /><input id="name" name="name" autoComplete="name" maxLength={100} value={name} onChange={e => setName(e.target.value)} required /></div></label>}
      <label htmlFor="email">{t('email')}<div className="input-with-icon"><Mail size={17} /><input id="email" name="email" type="email" autoComplete="email" maxLength={254} value={email} onChange={e => setEmail(e.target.value)} required /></div></label>
      <label htmlFor="password">{t('password')}<div className="input-with-icon password-input"><LockKeyhole size={17} /><input id="password" name="password" type={show ? 'text':'password'} autoComplete={registration ? 'new-password':'current-password'} maxLength={128} value={password} onChange={e => setPassword(e.target.value)} required /><button className="icon-button" type="button" aria-label={t(show ? 'hidePassword':'showPassword')} onClick={() => setShow(!show)}>{show ? <EyeOff size={17} />:<Eye size={17} />}</button></div></label>
      {registration && <><div className={`password-meter strength-${strength}`}><div>{[1,2,3,4,5].map(n => <span key={n} className={strength >= n ? 'filled' : ''} />)}</div><span>{t(strength >= 5 ? 'strong' : strength >= 3 ? 'fair' : 'weak')}</span></div><p className="password-hint">{t('passwordHint')}</p><label htmlFor="confirm-password">{t('confirmPassword')}<div className="input-with-icon"><LockKeyhole size={17} /><input id="confirm-password" name="confirm-password" type={show ? 'text':'password'} autoComplete="new-password" maxLength={128} value={confirmation} onChange={e => setConfirmation(e.target.value)} required /></div></label></>}
      {error && <div className="notice danger" role="alert">{error}</div>}<button className="button primary" type="submit" disabled={busy}>{busy && <LoaderCircle size={17} className="spin" />}{t(busy ? 'loading' : registration ? 'register':'login')}</button>
    </form><p className="auth-navigation">{t(registration ? 'alreadyAccount':'noAccountYet')} <Link to={registration ? '/login':'/register'}>{t(registration ? 'login':'register')}</Link></p><div className="auth-divider"><span>{t('or')}</span></div><button className="button secondary demo-auth-button" onClick={() => { startDemo(); navigate('/app'); }}><FlaskConical size={17} />{t('tryDemo')}</button><p className="auth-cookie"><LockKeyhole size={12} />{t('cookieNote')}</p></main></div></div>;
}
export default function Login() { return <AuthForm />; }
