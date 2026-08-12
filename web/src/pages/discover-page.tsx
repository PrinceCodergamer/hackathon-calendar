import { useCallback, useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Search, SlidersHorizontal } from 'lucide-react';
import { api } from '@/lib/api';
import type { Hackathon, HackathonSource, View } from '@/lib/types';
import { cn, sourceLabel } from '@/lib/utils';
import { HackathonCard } from '@/components/hackathon-card';
import { DetailDialog } from '@/components/detail-dialog';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import { stagger } from '@/motion/config';

const VIEWS: Array<{ value: View; label: string }> = [
  { value: 'all', label: 'All' },
  { value: 'new', label: 'New' },
  { value: 'upcoming', label: 'Upcoming' },
  { value: 'registered', label: 'Participated' },
];

const SOURCES: HackathonSource[] = ['unstop', 'devfolio', 'devpost', 'commudle'];

export function DiscoverPage() {
  const [view, setView] = useState<View>('all');
  const [q, setQ] = useState('');
  const [source, setSource] = useState<HackathonSource | 'all'>('all');
  const [hacks, setHacks] = useState<Hackathon[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [debouncedQ, setDebouncedQ] = useState('');
  const [selected, setSelected] = useState<Hackathon | null>(null);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedQ(q.trim()), 250);
    return () => clearTimeout(t);
  }, [q]);

  const load = useCallback(async () => {
    setHacks(null);
    setError(null);
    try {
      setHacks(await api.hackathons({ view, q: debouncedQ || undefined, source: source === 'all' ? undefined : source }));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load hackathons');
    }
  }, [view, debouncedQ, source]);

  useEffect(() => {
    void load();
  }, [load]);

  const open = async (h: Hackathon) => {
    setSelected(h);
    try {
      const full = await api.hackathon(h.id);
      setSelected(full);
    } catch {
      /* card snapshot still works */
    }
  };

  const counts = useMemo(() => hacks?.length ?? 0, [hacks]);

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Discover</h1>
        <p className="text-sm text-ink-2">Search all four platforms, filter by status, tap any card for the full story.</p>
      </header>

      {/* Search + source */}
      <div className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-3" />
          <Input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search hackathons…"
            className="pl-9"
            aria-label="Search hackathons"
          />
        </div>
        <div className="flex items-center gap-1.5">
          <SlidersHorizontal className="h-4 w-4 text-ink-3" />
          {SOURCES.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setSource(source === s ? 'all' : s)}
              className={cn(
                'rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors',
                source === s ? 'bg-brand text-brand-foreground' : 'bg-secondary text-ink-1 hover:text-ink',
              )}
            >
              {sourceLabel[s]}
            </button>
          ))}
        </div>
      </div>

      {/* View chips */}
      <div className="flex flex-wrap items-center gap-1.5" role="tablist" aria-label="Filter by status">
        {VIEWS.map((v) => (
          <button
            key={v.value}
            type="button"
            role="tab"
            aria-selected={view === v.value}
            onClick={() => setView(v.value)}
            className={cn(
              'relative rounded-full px-3 py-1.5 text-xs font-medium transition-colors',
              view === v.value ? 'text-ink' : 'text-ink-2 hover:text-ink',
            )}
          >
            {view === v.value && (
              <motion.span
                layoutId="discover-view-pill"
                className="absolute inset-0 rounded-full bg-secondary"
                transition={{ type: 'spring', stiffness: 380, damping: 34 }}
              />
            )}
            <span className="relative z-10">{v.label}</span>
            {v.value === 'all' && <span className="relative z-10 ml-1 text-ink-3">· {counts}</span>}
          </button>
        ))}
      </div>

      {/* Results */}
      {hacks === null ? (
        <div className="space-y-2">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-28 rounded-lg" />
          ))}
        </div>
      ) : error ? (
        <p className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">{error}</p>
      ) : hacks.length === 0 ? (
        <div className="rounded-lg border border-dashed border-border p-10 text-center">
          <p className="text-sm font-medium text-ink">No hackathons match</p>
          <p className="mt-1 text-xs text-ink-2">Try a different search, source, or view.</p>
        </div>
      ) : (
        <motion.div variants={stagger(0.03)} initial="hidden" animate="visible" className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
          <AnimatePresence mode="popLayout">
            {hacks.map((h, i) => (
              <HackathonCard key={h.id} hack={h} index={i} onClick={open} />
            ))}
          </AnimatePresence>
        </motion.div>
      )}

      <DetailDialog hack={selected} onClose={() => setSelected(null)} />
    </div>
  );
}