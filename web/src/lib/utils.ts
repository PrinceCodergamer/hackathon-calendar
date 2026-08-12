import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

/** shadcn/utils — the single class-merge helper used everywhere. */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** Format a naive-UTC ISO string (`…Z`) in the user's chosen or local timezone. */
export function fmtDateTime(
  iso: string | null | undefined,
  timeZone?: string,
  opts: Intl.DateTimeFormatOptions = {},
): string {
  if (!iso) return '—';
  const date = new Date(iso);
  return new Intl.DateTimeFormat(undefined, {
    timeZone: timeZone || undefined,
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
    ...opts,
  }).format(date);
}

export function fmtDate(iso: string | null | undefined, opts: Intl.DateTimeFormatOptions = {}): string {
  if (!iso) return '—';
  return fmtDateTime(iso, undefined, { ...opts, hour: undefined, minute: undefined, second: undefined });
}

/** Whole-day event key used by the calendar month grid (YYYY-MM-DD). */
export function dayKey(iso: string | null | undefined): string | null {
  if (!iso) return null;
  return new Date(iso).toISOString().slice(0, 10);
}

/** Local date to YYYY-MM-DD (for the month grid's day-cells). */
export function toDayKey(date: Date): string {
  const y = date.getFullYear();
  const m = `${date.getMonth() + 1}`.padStart(2, '0');
  const d = `${date.getDate()}`.padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export function daysLeft(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const ms = new Date(iso).getTime() - Date.now();
  return Math.ceil(ms / 86_400_000);
}

export function initialOf(name: string | null | undefined): string {
  return (name || '?').trim().charAt(0).toUpperCase();
}

export function capitalize(s: string | null | undefined): string {
  if (!s) return '';
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export const sourceLabel: Record<string, string> = {
  unstop: 'Unstop',
  devfolio: 'Devfolio',
  devpost: 'Devpost',
  commudle: 'Commudle',
};

export function sourceLabelOf(source: string): string {
  return sourceLabel[source] ?? source;
}