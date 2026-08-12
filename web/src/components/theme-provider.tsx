import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';

/**
 * Theme — drives a `.dark` class on <html> (per shadcn skill: "dark mode MUST
 * be implemented via a provider that toggles a `.dark` class on <html>").
 * Three modes: 'light' | 'dark' | 'system'. Persisted in localStorage.
 */
type Mode = 'light' | 'dark' | 'system';
interface ThemeCtx {
  theme: Mode;
  resolved: 'light' | 'dark';
  setTheme: (t: Mode) => void;
  toggle: () => void;
}

const STORAGE_KEY = 'hackcal.theme';
const ThemeContext = createContext<ThemeCtx | null>(null);

function resolveSystem(): 'light' | 'dark' {
  if (typeof window === 'undefined') return 'dark';
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<Mode>(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    return saved === 'light' || saved === 'dark' || saved === 'system' ? saved : 'dark';
  });

  const [system, setSystem] = useState<'light' | 'dark'>(resolveSystem);

  useEffect(() => {
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const on = () => setSystem(resolveSystem());
    mq.addEventListener('change', on);
    return () => mq.removeEventListener('change', on);
  }, []);

  const resolved: 'light' | 'dark' = theme === 'system' ? system : theme;

  useEffect(() => {
    document.documentElement.classList.toggle('dark', resolved === 'dark');
    document.documentElement.style.colorScheme = resolved;
  }, [resolved]);

  const setTheme = useCallback((t: Mode) => {
    setThemeState(t);
    localStorage.setItem(STORAGE_KEY, t);
  }, []);

  const toggle = useCallback(() => {
    setThemeState((prev) => {
      const next: Mode = prev === 'dark' ? 'light' : 'dark';
      localStorage.setItem(STORAGE_KEY, next);
      return next;
    });
  }, []);

  const value = useMemo(
    () => ({ theme, resolved, setTheme, toggle }),
    [theme, resolved, setTheme, toggle],
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme(): ThemeCtx {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error('useTheme must be used within <ThemeProvider>');
  return ctx;
}