import { useCallback, useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { api } from '@/lib/api';
import type { CalendarEvent, Hackathon } from '@/lib/types';
import { toDayKey } from '@/lib/utils';
import { buildGrid, chipColor } from '@/lib/calendar';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Badge } from '@/components/ui/badge';
import { DeadlineChip } from '@/components/deadline-chip';
import { DetailDialog } from '@/components/detail-dialog';
// HackathonCard intentionally not used here — day rows are compact chips.
import { stagger, fadeUp } from '@/motion/config';

const WEEKDAYS = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'];

export function CalendarPage() {
  const today = new Date();
  const [viewDate, setViewDate] = useState({ y: today.getFullYear(), m: today.getMonth() + 1 });
  const [events, setEvents] = useState<CalendarEvent[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedDay, setSelectedDay] = useState<string | null>(null);
  const [selectedHack, setSelectedHack] = useState<Hackathon | null>(null);
  const [hackCache, setHackCache] = useState<Record<number, Hackathon>>({});

  const load = useCallback(async (y: number, m: number) => {
    setEvents(null);
    setError(null);
    try {
      const rows = await api.calendar(y, m, 'all');
      const pal: Record<number, Hackathon> = {};
      rows.forEach((e) => {
        pal[e.id] = {
          id: e.id,
          source: e.source,
          source_id: String(e.id),
          title: e.title,
          url: e.url,
          registration_deadline: null,
          submission_deadline: null,
          start_date: e.day,
          end_date: null,
          prizes: null,
          location: null,
          mode: null,
          problem_statement_url: null,
          tracked: false,
          registered: e.registered,
          created_at: null,
        };
      });
      setHackCache((prev) => ({ ...prev, ...pal }));
      setEvents(rows);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load calendar');
    }
  }, []);

  useEffect(() => {
    void load(viewDate.y, viewDate.m);
  }, [viewDate, load]);

  const cells = useMemo(() => buildGrid(viewDate.y, viewDate.m), [viewDate]);
  const byDay = useMemo(() => {
    const map: Record<string, CalendarEvent[]> = {};
    events?.forEach((e) => {
      (map[e.day] ??= []).push(e);
    });
    return map;
  }, [events]);

  const move = (dir: 1 | -1) => {
    setViewDate(({ y, m }) => {
      let nm = m + dir;
      let ny = y;
      if (nm < 1) {
        nm = 12;
        ny -= 1;
      } else if (nm > 12) {
        nm = 1;
        ny += 1;
      }
      return { y: ny, m: nm };
    });
  };

  const openHack = async (h: Hackathon) => {
    setSelectedHack(h);
    try {
      const full = await api.hackathon(h.id);
      setSelectedHack(full);
    } catch {
      /* card snapshot still works */
    }
  };

  const monthLabel = (y: number, m: number) =>
    new Date(y, m - 1, 1).toLocaleDateString('en-US', { month: 'long', year: 'numeric' });

  return (
    <div className="space-y-4">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Calendar</h1>
          <p className="text-sm text-ink-2">Every deadline, submission and start date in one grid.</p>
        </div>
      </header>

      {/* Month switcher */}
      <div className="flex items-center justify-between rounded-lg border border-border bg-card p-2">
        <Button variant="ghost" size="icon" onClick={() => move(-1)} aria-label="Previous month">
          <ChevronLeft className="h-4 w-4" />
        </Button>
        <AnimatePresence mode="wait">
          <motion.h2
            key={`${viewDate.y}-${viewDate.m}`}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.2 }}
            className="min-w-[140px] text-center text-sm font-semibold text-ink"
          >
            {monthLabel(viewDate.y, viewDate.m)}
          </motion.h2>
        </AnimatePresence>
        <Button variant="ghost" size="icon" onClick={() => move(1)} aria-label="Next month">
          <ChevronRight className="h-4 w-4" />
        </Button>
      </div>

      {/* Grid */}
      {events === null ? (
        <div className="grid grid-cols-7 gap-1.5">
          {Array.from({ length: 35 }).map((_, i) => (
            <Skeleton key={i} className="aspect-square rounded-md" />
          ))}
        </div>
      ) : error ? (
        <p className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">{error}</p>
      ) : (
        <motion.div
          variants={stagger(0.02)}
          initial="hidden"
          animate="visible"
          className="grid grid-cols-7 gap-1.5"
        >
          {WEEKDAYS.map((d) => (
            <div key={d} className="py-1 text-center text-[11px] font-medium uppercase tracking-wide text-ink-2">
              {d}
            </div>
          ))}
          {cells.map(({ date, inMonth }, i) => {
            const key = toDayKey(date);
            const chips = byDay[key] ?? [];
            const isToday = key === toDayKey(new Date());
            const selected = selectedDay === key;
            return (
              <motion.button
                key={`${key}-${i}`}
                variants={fadeUp}
                type="button"
                onClick={() => setSelectedDay(selected ? null : key)}
                whileTap={{ scale: 0.92 }}
                className={[
                  'relative flex aspect-square flex-col items-center justify-start gap-0.5 rounded-md p-0.5 text-xs transition-colors',
                  inMonth ? 'text-ink' : 'text-ink-3',
                  selected ? 'bg-brand/15 ring-1 ring-brand/30' : 'hover:bg-secondary',
                ].join(' ')}
              >
                <span
                  className={[
                    'flex h-5 w-5 items-center justify-center rounded-full',
                    isToday ? 'bg-brand text-brand-foreground' : '',
                  ].join(' ')}
                >
                  {date.getDate()}
                </span>
                <div className="flex max-w-full flex-wrap justify-center gap-0.5">
                  {chips.slice(0, 3).map((e, ci) => (
                    <span key={ci} className={chipColor(e.kind)} />
                  ))}
                  {chips.length > 3 && <span className="text-[9px] text-ink-3">+{chips.length - 3}</span>}
                </div>
              </motion.button>
            );
          })}
        </motion.div>
      )}

      {/* Day sheet */}
      <AnimatePresence>
        {selectedDay && (
          <motion.section
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 16 }}
            className="space-y-2 border-t border-border pt-4"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-ink">
                {new Date(`${selectedDay}T12:00:00`).toLocaleDateString('en-US', {
                  weekday: 'long',
                  month: 'short',
                  day: 'numeric',
                })}
              </h3>
              {(byDay[selectedDay]?.length ?? 0) > 0 && (
                <Badge variant="outline">{byDay[selectedDay].length}</Badge>
              )}
            </div>
            {(byDay[selectedDay] ?? []).length === 0 ? (
              <p className="rounded-lg border border-dashed border-border p-4 text-center text-sm text-ink-2">
                Nothing scheduled.
              </p>
            ) : (
              <div className="space-y-2">
                {byDay[selectedDay].map((e, i) => (
                  <DayRow key={e.id} e={e} onClick={() => openHack(hackCache[e.id])} delay={i * 0.04} />
                ))}
              </div>
            )}
          </motion.section>
        )}
      </AnimatePresence>

      <DetailDialog hack={selectedHack} onClose={() => setSelectedHack(null)} />
    </div>
  );
}

function DayRow({ e, onClick, delay }: { e: CalendarEvent; onClick: () => void; delay: number }) {
  return (
    <motion.button
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.22 }}
      type="button"
      onClick={onClick}
      whileTap={{ scale: 0.98 }}
      className="flex w-full items-center justify-between rounded-lg border border-border bg-card px-3 py-2.5 text-left shadow-card hover:shadow-card-hover"
    >
      <div className="min-w-0">
        <p className="truncate text-sm font-medium text-ink">{e.title}</p>
        <p className="mt-0.5 flex items-center gap-1 text-xs">
          <DeadlineChip kind={e.kind} label={e.kind_label} />
          <span className="text-ink-3">·</span>
          <span className="uppercase text-ink-3">{e.source}</span>
        </p>
      </div>
      {e.registered && <span className="h-2 w-2 shrink-0 rounded-full bg-brand" />}
    </motion.button>
  );
}