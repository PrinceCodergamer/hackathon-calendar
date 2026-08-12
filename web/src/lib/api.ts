/**
 * Central API client (single data layer for every tab — per frontend-master
 * "centralize API calls" rule). The Clerk session token is set once at app
 * boot after auth resolves; every request then carries `Authorization: Bearer`.
 */
import type {
  CalendarEvent,
  Hackathon,
  HackathonDetail,
  HackathonSource,
  Me,
  Person,
  SyncReport,
  View,
} from './types';

const API_BASE = (import.meta.env.VITE_API_BASE ?? '').replace(/\/$/, '');
let authToken: string | null = null;

export function setAuthToken(token: string | null) {
  authToken = token;
}

export const hasToken = () => Boolean(authToken);

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...(init.body && !(init.body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}),
    ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
    ...(init.headers as Record<string, string> | undefined),
  };
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch {
      /* keep statusText */
    }
    throw new Error(String(detail));
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  me: () => request<Me>('/api/me'),

  setPrefs: (reminder_lookahead_days: number[]) =>
    request<{ reminder_lookahead_days: number[] }>('/api/me/prefs', {
      method: 'PUT',
      body: JSON.stringify({ reminder_lookahead_days }),
    }),

  calendar: (year: number, month: number, view: View = 'all') =>
    request<CalendarEvent[]>(`/api/calendar?year=${year}&month=${month}&view=${view}`),

  hackathons: (params: { view?: View; q?: string; source?: string; limit?: number } = {}) => {
    const sp = new URLSearchParams();
    if (params.view) sp.set('view', params.view);
    if (params.q) sp.set('q', params.q);
    if (params.source) sp.set('source', params.source);
    sp.set('limit', String(params.limit ?? 300));
    const qs = sp.toString();
    return request<Hackathon[]>(`/api/hackathons${qs ? `?${qs}` : ''}`);
  },

  hackathon: (id: number) => request<HackathonDetail>(`/api/hackathons/${id}`),

  addTeammate: (hackId: number, body: { name?: string; contact?: string; role?: string; person_id?: number }) =>
    request<Teammateish>(`/api/hackathons/${hackId}/teammates`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  removeTeammate: (hackId: number, personId: number) =>
    request<void>(`/api/hackathons/${hackId}/teammates/${personId}`, { method: 'DELETE' }),

  scrapeTeam: (hackId: number) =>
    request<{ found: Array<{ name: string; role: string | null }> }>(`/api/scrape-team/${hackId}`, {
      method: 'POST',
    }),

  people: (q?: string) => request<Person[]>(`/api/people${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  personHackathons: (personId: number) =>
    request<(Hackathon & { role: string | null })[]>(`/api/people/${personId}/hackathons`),

  subscribe: (hackId: number, registered: boolean = true) =>
    request<{ registered: boolean; tracked: boolean }>(`/api/hackathons/${hackId}/subscribe`, {
      method: 'POST',
      body: JSON.stringify({ registered }),
    }),

  unsubscribe: (hackId: number) =>
    request<void>(`/api/hackathons/${hackId}/subscribe`, { method: 'DELETE' }),

  /** Upload a saved Playwright storage_state. Uses the Clerk bearer already
   *  attached globally; the backend also accepts a bare UPLOAD_TOKEN for
   *  scripted, non-browser uploads. */
  uploadSession: (source: HackathonSource, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return request<{ source: string; bytes: number }>(`/api/sessions/${source}`, {
      method: 'POST',
      body: fd,
    });
  },

  syncSession: (source: HackathonSource) =>
    request<SyncReport>(`/api/sessions/${source}/sync`, { method: 'POST' }),

  refresh: () => request<{ counts: Record<string, number> }>('/api/refresh', { method: 'POST' }),
};

// Minimal local shape (matches the POST teammate response).
export interface Teammateish {
  person_id: number;
  name: string;
  contact: string | null;
  role: string | null;
}