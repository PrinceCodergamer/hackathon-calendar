import { useCallback, useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Bell, CheckCircle2, Globe, LogOut, Monitor, Moon, Sun, UserRound } from 'lucide-react';
import { useClerk } from '@clerk/clerk-react';
import { toast } from 'sonner';
import { api } from '@/lib/api';
import type { Me } from '@/lib/types';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { useTheme } from '@/components/theme-provider';
import { fadeUp, stagger } from '@/motion/config';

const THEME_OPTS = [
  { value: 'light', label: 'Light', icon: Sun },
  { value: 'dark', label: 'Dark', icon: Moon },
  { value: 'system', label: 'System', icon: Monitor },
] as const;

type ReminderDays = '1' | '2' | '3' | '7';

export function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { signOut } = useClerk();
  const [me, setMe] = useState<Me | null>(null);
  const [remindDays, setRemindDays] = useState<ReminderDays>('3');

  useEffect(() => {
    api
      .me()
      .then((m) => {
        setMe(m);
        // A single-element override maps onto the radio; multi-value defaults
        // (REMINDER_LOOKAHEAD_DAYS in .env) just fall back to the default radio.
        const list = m.reminder_lookahead_days ?? [];
        if (list.length === 1 && ['1', '2', '3', '7'].includes(String(list[0]))) {
          setRemindDays(String(list[0]) as ReminderDays);
        }
      })
      .catch(() => setMe(null));
  }, []);

  const onTheme = useCallback((v: 'light' | 'dark' | 'system') => setTheme(v), [setTheme]);

  const onRemind = async (d: ReminderDays) => {
    setRemindDays(d);
    try {
      await api.setPrefs([Number(d)]);
      toast.success(`Telegram reminders ${d} day${d === '1' ? '' : 's'} before`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not save reminder setting');
    }
  };

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Settings</h1>
        <p className="text-sm text-ink-2">Look, notifications and connection — everything that makes it yours.</p>
      </header>

      <motion.div variants={stagger(0.05)} initial="hidden" animate="visible" className="space-y-4">
        {/* Appearance */}
        <motion.section variants={fadeUp} className="rounded-lg border border-border bg-card p-4">
          <h2 className="text-sm font-semibold text-ink">Appearance</h2>
          <p className="mt-0.5 text-xs text-ink-2">Two hand-tuned looks — dark follows Linear, light follows Cal.com.</p>
          <div className="mt-3 grid grid-cols-3 gap-1.5" role="radiogroup" aria-label="Theme">
            {THEME_OPTS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                role="radio"
                aria-checked={theme === opt.value}
                onClick={() => onTheme(opt.value)}
                className={cn(
                  'relative flex items-center justify-center gap-1.5 rounded-md border px-3 py-2 text-sm font-medium transition-colors',
                  theme === opt.value ? 'border-brand/40 bg-brand/10 text-ink' : 'border-border text-ink-2 hover:bg-secondary/60',
                )}
              >
                {theme === opt.value && (
                  <motion.span layoutId="theme-opt" className="absolute inset-0 rounded-md bg-brand/10" transition={{ type: 'spring', stiffness: 400, damping: 34 }} />
                )}
                <opt.icon className="relative z-10 h-4 w-4" />
                <span className="relative z-10">{opt.label}</span>
              </button>
            ))}
          </div>
        </motion.section>

        {/* Reminders */}
        <motion.section variants={fadeUp} className="rounded-lg border border-border bg-card p-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-ink">
            <Bell className="h-4 w-4" /> Reminders
          </h2>
          <p className="mt-0.5 text-xs text-ink-2">Telegram stays your alarm — remind me this many days before a deadline.</p>
          <div className="mt-3 flex gap-1.5" role="radiogroup" aria-label="Reminder lead time">
            {(['1', '2', '3', '7'] as ReminderDays[]).map((d) => (
              <button
                key={d}
                type="button"
                role="radio"
                aria-checked={remindDays === d}
                onClick={() => void onRemind(d)}
                className={cn(
                  'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                  remindDays === d ? 'bg-brand text-brand-foreground' : 'bg-secondary text-ink-1 hover:text-ink',
                )}
              >
                {d} day{d === '1' ? '' : 's'}
              </button>
            ))}
          </div>
        </motion.section>

        {/* Connection */}
        <motion.section variants={fadeUp} className="rounded-lg border border-border bg-card p-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-ink">
            <Globe className="h-4 w-4" /> Connection
          </h2>
          <div className="mt-3 space-y-2 text-sm">
            <Row label="Status" value={me ? 'Connected' : '…'} tone={me ? 'ok' : 'warn'} />
            <Row label="Account" value={me?.email ?? '—'} tone={me ? 'ok' : 'warn'} />
            <Row label="Chat ID" value={me?.chat_id ? String(me.chat_id) : '—'} />
            <Row label="Tracked" value={me ? `${me.tracked_count} hackathons` : '—'} />
            <Row label="Registered" value={me ? `${me.registered_count} hackathons` : '—'} />
          </div>
        </motion.section>

        <Separator />

        <motion.footer variants={fadeUp} className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs text-ink-2">
            <UserRound className="h-4 w-4" />
            {me?.name ?? 'Owner'} · Hackathon Calendar v0.3
          </div>
          <Button variant="outline" size="sm" onClick={() => void signOut()}>
            <LogOut className="h-3.5 w-3.5" /> Sign out
          </Button>
        </motion.footer>
      </motion.div>
    </div>
  );
}

function Row({ label, value, tone }: { label: string; value: string; tone?: 'ok' | 'warn' }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span className="text-ink-2">{label}</span>
      <span className={cn('flex items-center gap-1.5 text-ink', tone === 'ok' && 'text-launch', tone === 'warn' && 'text-ink-2')}>
        {tone === 'ok' && <CheckCircle2 className="h-3.5 w-3.5" />}
        {value}
      </span>
    </div>
  );
}