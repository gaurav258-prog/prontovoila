import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { ApiError } from '../lib/api';
import { deleteForm, exportForm, getForm, isInFlight, saveValues, type FormDetail } from '../services/forms';
import StatusTag from '../components/StatusTag';
import { useAuthStore } from '../store/authStore';
import { t } from '../i18n';

const POLL_MS = 2000;
const MAX_POLLS = 150; // 150 × 2 s = five minutes

function downloadName(filename: string): string {
  const base = filename.replace(/\.[^.]+$/, '') || 'form';
  return `${base}-filled.pdf`;
}

export default function ReviewPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const formId = Number(id);

  const [form, setForm] = useState<FormDetail | null>(null);
  const [missing, setMissing] = useState(false);
  // Edited values only, keyed by field id. Untouched fields are not sent back.
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [saveState, setSaveState] = useState<'idle' | 'saving' | 'saved' | 'failed'>('idle');
  const [busy, setBusy] = useState<'' | 'export' | 'delete'>('');
  const [notice, setNotice] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);

  const endSession = useCallback(() => {
    useAuthStore.getState().sessionEnded();
    navigate('/sign-in', { replace: true });
  }, [navigate]);

  const load = useCallback(async () => {
    try {
      const detail = await getForm(formId);
      setForm(detail);
      setMissing(false);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) endSession();
      // Only a real "not found" hides the form; a temporary failure keeps what is on screen.
      else if (err instanceof ApiError && err.status === 404) setMissing(true);
      else setNotice(t('errors.generic'));
    }
  }, [formId, endSession]);

  // A different form id means a different set of edits: start clean.
  useEffect(() => {
    setEdits({});
    setForm(null);
    setMissing(false);
    void load();
  }, [formId, load]);

  // Poll while the file is still being read, for at most five minutes.
  const inFlight = form ? isInFlight(form.status) : false;
  useEffect(() => {
    if (!inFlight) return;
    let ticks = 0;
    const timer = window.setInterval(() => {
      ticks += 1;
      if (ticks > MAX_POLLS) {
        window.clearInterval(timer);
        return;
      }
      void load();
    }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [inFlight, load]);

  const valueOf = (fieldId: number, saved: string | null) => {
    const key = String(fieldId);
    return key in edits ? edits[key] : saved ?? '';
  };

  // Only values that differ from what is saved count as changes (typing then reverting is not a change).
  const changes = form
    ? Object.fromEntries(
        Object.entries(edits).filter(([key, value]) => {
          const field = form.fields.find((f) => String(f.id) === key);
          return field !== undefined && value !== (field.value ?? '');
        }),
      )
    : {};
  const dirtyCount = Object.keys(changes).length;
  const filled = form ? form.fields.filter((f) => valueOf(f.id, f.value).trim() !== '').length : 0;

  async function save() {
    if (!form || dirtyCount === 0) return;
    const sent = changes;
    setSaveState('saving');
    try {
      const updated = await saveValues(form.id, sent);
      setForm(updated);
      // Drop only what was sent. Anything typed while the request ran stays.
      setEdits((prev) =>
        Object.fromEntries(Object.entries(prev).filter(([key, value]) => sent[key] !== value)),
      );
      setSaveState('saved');
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) endSession();
      else setSaveState('failed');
    }
  }

  async function exportPdf() {
    if (!form) return;
    setNotice('');
    setBusy('export');
    try {
      const blob = await exportForm(form.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = downloadName(form.filename);
      a.click();
      // Release the link after the download has started (Safari can cancel it otherwise).
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) endSession();
      else if (err instanceof ApiError && err.status === 409) setNotice(t('review.exportNotAvailable'));
      else setNotice(t('review.exportFailed'));
    } finally {
      setBusy('');
    }
  }

  async function remove() {
    if (!form) return;
    setBusy('delete');
    try {
      await deleteForm(form.id);
      navigate('/forms', { replace: true });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        endSession();
        return;
      }
      setNotice(t('review.deleteFailed'));
      setBusy('');
      setConfirmDelete(false);
    }
  }

  if (missing) {
    return (
      <AppShell>
        <Link to="/forms" className="pv-link">{t('review.back')}</Link>
        <p className="pv-muted">{t('review.notFound')}</p>
      </AppShell>
    );
  }
  if (!form) {
    return <AppShell><p className="pv-muted">{t('review.loading')}</p></AppShell>;
  }

  const isPdf = form.filename.toLowerCase().endsWith('.pdf');
  const ready = form.status === 'ready';

  return (
    <AppShell>
      <Link to="/forms" className="pv-link">{t('review.back')}</Link>
      <div className="pv-review-head">
        <h1 className="pv-h1 pv-filename">{form.filename}</h1>
        <StatusTag status={form.status} />
      </div>

      {ready && (
        <>
          <div className="pv-bar"><i style={{ width: `${form.fields.length ? (filled / form.fields.length) * 100 : 0}%` }} /></div>
          <div className="pv-muted">
            {[
              t('review.summary', { filled, total: form.fields.length }),
              dirtyCount > 0 ? t('review.unsaved') : saveState === 'saved' ? t('review.saved') : '',
              saveState === 'failed' ? t('review.saveFailed') : '',
            ].filter(Boolean).join(' · ')}
          </div>

          {form.fields.length === 0 && <p className="pv-muted">{t('review.noFields')}</p>}

          <div className="pv-fields">
            {form.fields.map((f) => (
              <label key={f.id} className={`pv-field${f.needs_review ? ' need' : ''}`}>
                <span className="pv-field-top">
                  <span className="pv-label-text">{f.label || f.name}</span>
                  {f.needs_review && <span className="pv-needs">{t('review.needsYou')}</span>}
                </span>
                {f.page > 0 && <span className="pv-muted">{t('review.pageLabel', { page: f.page })}</span>}
                <input
                  className="pv-input"
                  value={valueOf(f.id, f.value)}
                  onChange={(e) => setEdits((prev) => ({ ...prev, [String(f.id)]: e.target.value }))}
                  maxLength={2000}
                />
              </label>
            ))}
          </div>
          <p className="pv-muted">{t('review.fieldHint')}</p>

          <div className="pv-actions">
            <button className="pv-btn" onClick={save} disabled={dirtyCount === 0 || saveState === 'saving'}>
              {saveState === 'saving' ? t('review.saving') : t('review.save')}
            </button>
            <button className="pv-btn quiet" onClick={exportPdf} disabled={busy !== '' || dirtyCount > 0 || !isPdf}>
              {busy === 'export' ? t('review.exporting') : t('review.exportButton')}
            </button>
          </div>
          {dirtyCount > 0 && <p className="pv-muted">{t('review.unsaved')}</p>}
          {!isPdf && <p className="pv-muted">{t('review.exportNotAvailable')}</p>}
        </>
      )}

      {!ready && form.status !== 'error' && <p className="pv-muted">{t(`forms.statusHelp.${form.status}`)}</p>}
      {form.status === 'error' && <p className="pv-error">{form.error || t('forms.statusHelp.error')}</p>}

      {notice && <p className="pv-notice" role="status">{notice}</p>}

      <div className="pv-danger">
        {!confirmDelete ? (
          <button className="pv-btn bad" onClick={() => setConfirmDelete(true)} disabled={busy !== ''}>
            {t('review.deleteButton')}
          </button>
        ) : (
          <div className="pv-confirm">
            <strong>{t('review.deleteTitle')}</strong>
            <p className="pv-muted">{t('review.deleteBody')}</p>
            <div className="pv-actions">
              <button className="pv-btn bad" onClick={remove} disabled={busy !== ''}>{t('review.deleteConfirm')}</button>
              <button className="pv-btn quiet" onClick={() => setConfirmDelete(false)}>{t('review.cancel')}</button>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
