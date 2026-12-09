import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import ArchIcon from './ArchIcon';
import { t } from '../i18n';

export default function AppShell({ children }: { children: React.ReactNode }) {
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const navigate = useNavigate();

  async function signOut() {
    await logout();
    navigate('/sign-in', { replace: true });
  }

  return (
    <div className="pv-shell">
      <header className="pv-top">
        <Link to="/forms" className="pv-brand">
          <ArchIcon size={20} light />
          <span>{t('brand')}</span>
        </Link>
        <div className="pv-top-right">
          {user && <span className="pv-email">{user.email}</span>}
          <button className="pv-link" onClick={signOut}>{t('nav.signOut')}</button>
        </div>
      </header>
      <main className="pv-main">{children}</main>
      <nav className="pv-tabs" aria-label={t('nav.label')}>
        <NavLink to="/forms" className={({ isActive }) => (isActive ? 'on' : undefined)}>
          {t('nav.forms')}
        </NavLink>
        <NavLink to="/privacy" className={({ isActive }) => (isActive ? 'on' : undefined)}>
          {t('nav.privacy')}
        </NavLink>
      </nav>
    </div>
  );
}
