import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import Loading from './Loading';
export default function ProtectedRoute() {
  const { user, demo, loading } = useAuth(); const location = useLocation();
  if (loading) return <Loading />;
  return user || demo ? <Outlet /> : <Navigate to="/login" state={{ from: location.pathname }} replace />;
}
