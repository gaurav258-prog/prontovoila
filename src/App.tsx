import { Navigate, Route, Routes } from 'react-router-dom';
import SignInPage from './pages/SignInPage';
import FormsPage from './pages/FormsPage';
import ReviewPage from './pages/ReviewPage';
import RequireAuth from './components/RequireAuth';
import TermsPage from './pages/legal/TermsPage';
import PrivacyPage from './pages/legal/PrivacyPage';
import CookiePage from './pages/legal/CookiePage';
import GdprPage from './pages/legal/GdprPage';
import SecurityPage from './pages/legal/SecurityPage';

function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/forms" replace />} />
      <Route path="/sign-in" element={<SignInPage />} />
      <Route path="/login" element={<Navigate to="/sign-in" replace />} />
      <Route path="/forms" element={<RequireAuth><FormsPage /></RequireAuth>} />
      <Route path="/forms/:id" element={<RequireAuth><ReviewPage /></RequireAuth>} />
      {/* Legal (static content, no account needed) */}
      <Route path="/terms" element={<TermsPage />} />
      <Route path="/privacy" element={<PrivacyPage />} />
      <Route path="/cookies" element={<CookiePage />} />
      <Route path="/gdpr" element={<GdprPage />} />
      <Route path="/security" element={<SecurityPage />} />
      <Route path="*" element={<Navigate to="/forms" replace />} />
    </Routes>
  );
}

export default App;
