import { apiBlob, apiFetch } from '../lib/api';

export type FormStatus = 'uploaded' | 'detecting' | 'ready' | 'error';

export interface FormSummary {
  id: number;
  filename: string;
  status: FormStatus;
  note: string;
  error: string;
  created_at: string;
}

export interface FormField {
  id: number;
  name: string;
  label: string;
  page: number;
  kind: string;
  needs_review: boolean;
  value: string | null;
}

export interface FormDetail extends FormSummary {
  fields: FormField[];
}

export interface UploadResult extends FormSummary {
  duplicate: boolean;
}

export const listForms = () => apiFetch<FormSummary[]>('/forms');

export const getForm = (id: number) => apiFetch<FormDetail>(`/forms/${id}`);

export function uploadForm(file: File): Promise<UploadResult> {
  const body = new FormData();
  body.append('file', file, file.name);
  return apiFetch<UploadResult>('/forms', { method: 'POST', body });
}

// Values are keyed by field id, as the backend expects. Empty string clears a value.
export const saveValues = (id: number, values: Record<string, string>) =>
  apiFetch<FormDetail>(`/forms/${id}`, {
    method: 'PUT',
    body: JSON.stringify({ values }),
  });

export const deleteForm = (id: number) => apiFetch<void>(`/forms/${id}`, { method: 'DELETE' });

export const exportForm = (id: number) => apiBlob(`/forms/${id}/export`, { method: 'POST' });

export function isInFlight(status: FormStatus): boolean {
  return status === 'uploaded' || status === 'detecting';
}
