// Client for the Django backend (decision 0003). Same-origin: Vite proxies /api in dev,
// and the reverse proxy does the same in production, so no CORS and no secrets in the bundle.

const BASE = '/api/v1';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function readCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

let csrfReady: Promise<void> | null = null;

// Fetches the CSRF cookie once per page load. The backend checks the token on every
// state-changing request (accounts/csrf.py), so the browser must hold the cookie first.
export function ensureCsrf(): Promise<void> {
  if (!csrfReady) {
    // On failure, forget the attempt so the next write tries again.
    csrfReady = fetch(`${BASE}/auth/csrf`, { credentials: 'include', signal: AbortSignal.timeout(TIMEOUT_MS) })
      .then((res) => {
        if (!res.ok) throw new ApiError(res.status, `Request failed (${res.status})`);
      })
      .catch((err: unknown) => {
        csrfReady = null;
        throw err;
      });
  }
  return csrfReady;
}

// No request may hang forever: a stuck call would leave buttons disabled until a reload.
const TIMEOUT_MS = 60_000;

async function send(path: string, init: RequestInit): Promise<Response> {
  const method = (init.method || 'GET').toUpperCase();
  const headers = new Headers(init.headers);
  if (method !== 'GET' && method !== 'HEAD') {
    await ensureCsrf();
    const token = readCookie('csrftoken');
    if (token) headers.set('X-CSRFToken', token);
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    method,
    headers,
    credentials: 'include',
    signal: init.signal ?? AbortSignal.timeout(TIMEOUT_MS),
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body?.detail === 'string') message = body.detail;
    } catch {
      // not JSON; keep the generic message
    }
    throw new ApiError(res.status, message);
  }
  return res;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await send(path, init);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

// For file downloads (the filled PDF). Returns the file as a Blob.
export async function apiBlob(path: string, init: RequestInit = {}): Promise<Blob> {
  const res = await send(path, init);
  return res.blob();
}
