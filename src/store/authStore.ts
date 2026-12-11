import { create } from 'zustand';
import { apiFetch, ApiError } from '../lib/api';

// Sessions are the backend's database sessions in an HttpOnly cookie (decision 0002).
// The browser never holds a token the page can read.

interface AuthUser {
  id: string;
  email: string;
}

type Result = { success: boolean; error?: string };

interface AuthState {
  user: AuthUser | null;
  isLoggedIn: boolean;
  loading: boolean;
  // The backend has no display name yet, so `name` is accepted but not stored.
  signup: (email: string, name: string, password: string) => Promise<Result>;
  login: (email: string, password: string) => Promise<Result>;
  demo: () => Promise<Result>;
  loginWithGoogle: () => Promise<Result>;
  logout: () => Promise<void>;
  resetPassword: (email: string) => Promise<Result>;
  updatePassword: (newPassword: string) => Promise<Result>;
  hydrate: () => Promise<void>;
  // Called when the server says the session has ended (401), so the page
  // stops believing it is signed in and does not bounce between screens.
  sessionEnded: () => void;
}

const NOT_YET = 'This is not available yet.';

function toError(err: unknown, fallback: string): Result {
  if (err instanceof ApiError) return { success: false, error: err.message };
  return { success: false, error: fallback };
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isLoggedIn: false,
  loading: true,

  signup: async (email, _name, password) => {
    try {
      const user = await apiFetch<AuthUser>('/auth/signup', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      set({ user, isLoggedIn: true });
      return { success: true };
    } catch (err) {
      return toError(err, 'Sign up failed. Please try again.');
    }
  },

  login: async (email, password) => {
    try {
      const user = await apiFetch<AuthUser>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      set({ user, isLoggedIn: true });
      return { success: true };
    } catch (err) {
      return toError(err, 'Login failed. Please try again.');
    }
  },

  demo: async () => {
    try {
      const user = await apiFetch<AuthUser>('/auth/demo', { method: 'POST', body: '{}' });
      set({ user, isLoggedIn: true });
      return { success: true };
    } catch (err) {
      return toError(err, 'The demo is not available right now.');
    }
  },

  // No backend route yet (later package). Say so plainly rather than fail silently.
  loginWithGoogle: async () => ({ success: false, error: NOT_YET }),
  resetPassword: async () => ({ success: false, error: NOT_YET }),
  updatePassword: async () => ({ success: false, error: NOT_YET }),

  logout: async () => {
    // Clear the local state even if the server call fails, so the user is never stuck signed in here.
    try {
      await apiFetch<void>('/auth/logout', { method: 'POST' });
    } catch {
      // The session cookie may still exist on the server; it expires on its own (7 days).
    }
    set({ user: null, isLoggedIn: false });
  },

  sessionEnded: () => set({ user: null, isLoggedIn: false }),

  hydrate: async () => {
    set({ loading: true });
    try {
      const user = await apiFetch<AuthUser>('/auth/me');
      set({ user, isLoggedIn: true, loading: false });
    } catch {
      set({ user: null, isLoggedIn: false, loading: false });
    }
  },
}));
