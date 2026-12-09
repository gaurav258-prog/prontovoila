import { Navigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';

// Every app page except sign-in needs a signed-in user. Checked against the backend on load.
export default function RequireAuth({ children }: { children: React.ReactNode }) {
  const isLoggedIn = useAuthStore((s) => s.isLoggedIn);
  const loading = useAuthStore((s) => s.loading);

  if (loading) return <div className="pv-center">…</div>;
  if (!isLoggedIn) return <Navigate to="/sign-in" replace />;
  return <>{children}</>;
}
