import type { FormStatus } from '../services/forms';
import { t } from '../i18n';

// Status is always a word plus a dot, so it never depends on colour alone.
export default function StatusTag({ status }: { status: FormStatus }) {
  return (
    <span className={`pv-tag pv-tag-${status}`}>
      <span className="pv-dot" aria-hidden="true" />
      {t(`forms.status.${status}`)}
    </span>
  );
}
