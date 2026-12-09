import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import AppShell from '../components/AppShell';
import { ApiError } from '../lib/api';
import { useAuthStore } from '../store/authStore';
import { isInFlight, listForms, uploadForm, type FormSummary } from '../services/forms';
import StatusTag from '../components/StatusTag';
import { t } from '../i18n';

const MAX_BYTES = 20 * 1024 * 1024;
const POLL_MS = 2000;
const MAX_POLLS = 150; // 150 × 2 s = five minutes

export default function FormsPage() {
  const navigate = useNavigate();
  const [forms, setForms] = useState<FormSummary[] | null>(null);
  const [notice, setNotice] = useState('');
  const [uploading, setUploading] = useState(false);
  const [over, setOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const endSession = useCallback(() => {
    useAuthStore.getState().sessionEnded();
    navigate('/sign-in', { replace: true });
  }, [navigate]);

  const refresh = useCallback(async () => {
    try {
      setForms(await listForms());
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) endSession();
      else setNotice(t('errors.generic'));
    }
  }, [endSession]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // Poll only while a file is still being read.
  const anyInFlight = forms?.some((f) => isInFlight(f.status)) ?? false;
  useEffect(() => {
    if (!anyInFlight) return;
    let ticks = 0;
    const timer = window.setInterval(() => {
      ticks += 1;
      if (ticks > MAX_POLLS) {
        window.clearInterval(timer);
        return;
      }
      void refresh();
    }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [anyInFlight, refresh]);

  async function handleFile(file: File) {
    if (uploading) return; // one upload at a time
    setNotice('');
    if (file.size > MAX_BYTES) {
      setNotice(t('forms.tooLarge'));
      return;
    }
    setUploading(true);
    try {
      // A duplicate upload returns the existing form, so opening it is the right result.
      const result = await uploadForm(file);
      navigate(`/forms/${result.id}`);
    } catch (err) {
      if (err instanceof ApiError && err.status === 413) setNotice(t('forms.tooLarge'));
      else if (err instanceof ApiError && err.status === 401) endSession();
      else setNotice(t('forms.uploadFailed'));
    } finally {
      setUploading(false);
    }
  }

  function onDrop(e: React.DragEvent) {
    e.preventDefault();
    setOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) void handleFile(file);
  }

  return (
    <AppShell>
      <h1 className="pv-h1">{t('forms.title')}</h1>

      <div
        className={`pv-drop${over ? ' over' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') inputRef.current?.click(); }}
      >
        <strong>{uploading ? t('forms.uploading') : t('forms.drop')}</strong>
        <div className="pv-muted">{t('forms.dropHint')}</div>
        <input
          ref={inputRef}
          type="file"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void handleFile(file);
            e.target.value = '';
          }}
        />
      </div>

      {notice && <p className="pv-notice" role="status">{notice}</p>}

      {forms === null && <p className="pv-muted">{t('review.loading')}</p>}
      {forms && forms.length === 0 && <p className="pv-muted">{t('forms.empty')}</p>}

      {forms && forms.length > 0 && (
        <ul className="pv-list">
          {forms.map((f) => (
            <li key={f.id} className="pv-row">
              <Link to={`/forms/${f.id}`} className="pv-row-link">
                <div className="pv-row-top">
                  <strong className="pv-filename">{f.filename}</strong>
                  <StatusTag status={f.status} />
                </div>
                <div className="pv-muted">{t(`forms.statusHelp.${f.status}`)}</div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </AppShell>
  );
}

