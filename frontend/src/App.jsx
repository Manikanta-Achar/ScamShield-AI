import { lazy, Suspense, useEffect } from 'react';
import { Routes, Route, Navigate, useLocation, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from './context/AuthContext';
import { ReportProvider } from './context/ReportContext';
import ProtectedRoute from './components/ProtectedRoute';
import AppLayout from './components/Sidebar';
import Loading from './components/Loading';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import { EmptyState } from './components/UI';

const Landing = lazy(() => import('./pages/Landing'));
const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Scan = lazy(() => import('./pages/Scan'));
const ScanResult = lazy(() => import('./pages/ScanResult'));
const History = lazy(() => import('./pages/History'));
const SafetyGuide = lazy(() => import('./pages/SafetyGuide'));
const PrivacyPolicy = lazy(() => import('./pages/PrivacyPolicy'));
const Profile = lazy(() => import('./pages/Profile'));

function PublicPage({ children }) { return <><Navbar /><main id="main-content" className="public-page container">{children}</main><Footer /></>; }
function NotFound() { const { t } = useTranslation(); return <PublicPage><EmptyState title={t('notFound')}><Link className="button primary" to="/">{t('returnHome')}</Link></EmptyState></PublicPage>; }
function ScrollManager() {
  const { pathname, hash } = useLocation();
  useEffect(() => {
    if (hash) { const timer = setTimeout(() => document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: 'smooth' }), 120); return () => clearTimeout(timer); }
    window.scrollTo({ top: 0 });
  }, [pathname, hash]);
  return null;
}
export default function App() {
  const { user, demo } = useAuth();
  return <ReportProvider key={demo ? 'demo' : user?.id || 'guest'}><ScrollManager /><a href="#main-content" className="skip-link">{useTranslation().t('getStarted')}</a><Suspense fallback={<Loading />}><Routes>
    <Route path="/" element={<Landing />} />
    <Route path="/login" element={<Login />} />
    <Route path="/register" element={<Register />} />
    <Route path="/safety-guide" element={<PublicPage><SafetyGuide /></PublicPage>} />
    <Route path="/privacy" element={<PublicPage><PrivacyPolicy publicView /></PublicPage>} />
    <Route element={<ProtectedRoute />}><Route path="/app" element={<AppLayout />}>
      <Route index element={<Dashboard />} />
      <Route path="scan" element={<Scan />} />
      <Route path="scan/:type" element={<Scan />} />
      <Route path="reports/:id" element={<ScanResult />} />
      <Route path="history" element={<History />} />
      <Route path="safety" element={<SafetyGuide />} />
      <Route path="privacy" element={<PrivacyPolicy />} />
      <Route path="profile" element={<Profile />} />
    </Route></Route>
    <Route path="/dashboard" element={<Navigate to="/app" replace />} />
    <Route path="/scan" element={<Navigate to="/app/scan" replace />} />
    <Route path="*" element={<NotFound />} />
  </Routes></Suspense></ReportProvider>;
}
