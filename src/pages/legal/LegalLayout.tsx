import { Link } from 'react-router-dom';
import ArchIcon from '../../components/ArchIcon';
import { t } from '../../i18n';

interface Props {
  title: string;
  updated: string;
  children: React.ReactNode;
}

// Public layout for the legal pages (no account needed). Every page carries the same notice:
// the text is a draft until the bracketed items are filled in and a lawyer has reviewed it.
export default function LegalLayout({ title, updated, children }: Props) {
  return (
    <div className="pv-shell">
      <header className="pv-top">
        <Link to="/forms" className="pv-brand">
          <ArchIcon size={20} light />
          <span>{t('brand')}</span>
        </Link>
        <Link to="/forms" className="pv-link">Forms</Link>
      </header>
      <main className="pv-main pv-legal">
        <h1 className="pv-h1">{title}</h1>
        <p className="pv-muted">Last updated: {updated}</p>
        <p className="pv-draft">
          Draft. Items in square brackets are not yet decided and must be filled in before this page is published.
          This text has not yet been reviewed by a lawyer.
        </p>
        {children}
      </main>
    </div>
  );
}

export function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="pv-section">
      <h2>{title}</h2>
      {children}
    </section>
  );
}
