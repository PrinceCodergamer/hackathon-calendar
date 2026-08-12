/** Shared API types — mirrors src/hackathon_calendar/web/routes.py shapes. */

export type View = 'all' | 'new' | 'registered' | 'upcoming';

export type HackathonSource = 'unstop' | 'devfolio' | 'devpost' | 'commudle';

export interface Hackathon {
  id: number;
  source: HackathonSource;
  source_id: string;
  title: string;
  url: string;
  registration_deadline: string | null; // naive-UTC iso + 'Z'
  submission_deadline: string | null;
  start_date: string | null;
  end_date: string | null;
  prizes: string[] | string | null;
  location: string | null;
  mode: string | null;
  problem_statement_url: string | null;
  tracked: boolean;
  registered: boolean;
  created_at: string | null;
}

export interface Teammate {
  person_id: number;
  name: string;
  contact: string | null;
  role: string | null;
}

export interface Announcement {
  kind: string | null;
  title: string | null;
  body: string | null;
  url: string | null;
  published_at: string | null;
}

export interface HackathonDetail extends Hackathon {
  teammates: Teammate[];
  announcements: Announcement[];
}

export interface Person {
  id: number;
  name: string;
  contact: string | null;
  hackathon_ids: number[];
  hackathon_count: number;
}

export interface CalendarEvent {
  day: string; // YYYY-MM-DD
  kind: 'registration' | 'submission' | 'start';
  kind_label: string;
  id: number;
  source: HackathonSource;
  title: string;
  registered: boolean;
  url: string;
}

export interface Me {
  email: string;
  name: string | null;
  chat_id: number;
  registered_count: number;
  tracked_count: number;
  registered_hackathon_ids: number[];
  tracked_hackathon_ids: number[];
  reminder_lookahead_days: number[];
}

export interface SyncReportItem {
  hackathon_id?: number;
  title: string;
  url: string;
}

export interface SyncReport {
  source: HackathonSource;
  matched: SyncReportItem[];
  unmatched: SyncReportItem[];
  pages_visited: number;
  error?: string;
}