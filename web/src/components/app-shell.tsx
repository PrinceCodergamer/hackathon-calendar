import { NavLink, Outlet } from 'react-router-dom';
import { motion } from 'framer-motion';
import { CalendarDays, Users, Plug, Settings, Search } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Brand } from './brand';
import { ThemeToggle } from './theme-toggle';

const TABS = [
  { to: '/', label: 'Calendar', icon: CalendarDays, end: true },
  { to: '/discover', label: 'Discover', icon: Search },
  { to: '/people', label: 'People', icon: Users },
  { to: '/connect', label: 'Connect', icon: Plug },
  { to: '/settings', label: 'Settings', icon: Settings },
];

/** App shell: desktop top-bar + mobile bottom-nav, outlets each tab page. */
export function AppShell() {
  return (
    <div className="min-h-dvh bg-background">
      {/* Desktop top bar */}
      <header className="sticky top-0 z-40 hidden items-center justify-between border-b border-border bg-background/80 px-6 py-3 backdrop-blur-md lg:flex">
        <div className="flex items-center gap-2.5">
          <Brand />
          <span className="text-sm font-semibold tracking-tight text-ink">Hackathon Calendar</span>
        </div>
        <nav className="flex items-center gap-1">
          {TABS.map((t) => (
            <NavLink
              key={t.to}
              to={t.to}
              end={t.end}
              className={({ isActive }) =>
                cn(
                  'inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                  isActive ? 'bg-secondary text-ink' : 'text-ink-1 hover:text-ink',
                )
              }
            >
              <t.icon className="h-4 w-4" />
              {t.label}
            </NavLink>
          ))}
        </nav>
        <ThemeToggle />
      </header>

      {/* Page */}
      <main className="mx-auto w-full max-w-5xl px-4 pb-24 pt-4 lg:pb-10">
        <Outlet />
      </main>

      {/* Mobile bottom nav (with active pill + spring indicator) */}
      <nav className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/90 backdrop-blur-lg safe-bottom lg:hidden">
        <div className="mx-auto grid max-w-md grid-cols-5">
          {TABS.map((t) => (
            <NavLink
              key={t.to}
              to={t.to}
              end={t.end}
              className="relative flex flex-col items-center gap-1 py-2.5"
            >
              {({ isActive }) => (
                <>
                  {isActive && (
                    <motion.span
                      layoutId="tab-pill"
                      className="absolute inset-x-3 top-1.5 bottom-1.5 rounded-lg bg-brand/12"
                      transition={{ type: 'spring', stiffness: 380, damping: 32 }}
                    />
                  )}
                  <t.icon
                    className={cn(
                      'relative z-10 h-5 w-5 transition-colors',
                      isActive ? 'text-brand' : 'text-ink-2',
                    )}
                  />
                  <span
                    className={cn(
                      'relative z-10 text-[10px] font-medium transition-colors',
                      isActive ? 'text-ink' : 'text-ink-2',
                    )}
                  >
                    {t.label}
                  </span>
                </>
              )}
            </NavLink>
          ))}
        </div>
      </nav>
    </div>
  );
}