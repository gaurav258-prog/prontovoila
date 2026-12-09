import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import ArchIcon from '../components/ArchIcon';
import { t } from '../i18n';

export default function SignInPage() {
  const isLoggedIn = useAuthStore((s) => s.isLoggedIn);
  const login = useAuthStore((s) => s.login);
  const signup = useAuthStore((s) => s.signup);
  const navigate = useNavigate();

  const [mode, setMode] = useState<'signin' | 'create'>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  if (isLoggedIn) return <Navigate to="/forms" replace />;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    setBusy(true);
    const result =
      mode === 'signin'
        ? await login(email.trim(), password)
        : await signup(email.trim(), '', password);
    setBusy(false);
    if (result.success) {
      navigate('/forms', { replace: true });
    } else {
      setError(result.error || t('signIn.failed'));
    }
  }

  const isCreate = mode === 'create';

  return (
    <div className="pv-auth">
      <div className="pv-auth-brand">
        <ArchIcon size={26} light />
        <span>{t('brand')}</span>
      </div>
      <h1 className="pv-h1">{isCreate ? t('signIn.createTitle') : t('signIn.title')}</h1>
      <p className="pv-muted">{isCreate ? t('signIn.createIntro') : t('signIn.intro')}</p>

      <form onSubmit={submit} className="pv-stack">
        <label className="pv-label">
          {t('signIn.email')}
          <input
            className="pv-input"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label className="pv-label">
          {t('signIn.password')}
          <input
            className="pv-input"
            type="password"
            autoComplete={isCreate ? 'new-password' : 'current-password'}
            required
            minLength={isCreate ? 12 : undefined}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {error && <p className="pv-error" role="alert">{error}</p>}
        <button className="pv-btn" type="submit" disabled={busy}>
          {busy ? t('signIn.working') : isCreate ? t('signIn.createSubmit') : t('signIn.submit')}
        </button>
      </form>

      <button className="pv-link pv-switch" onClick={() => { setError(''); setMode(isCreate ? 'signin' : 'create'); }}>
        {isCreate ? t('signIn.switchToSignIn') : t('signIn.switchToCreate')}
      </button>
    </div>
  );
}
