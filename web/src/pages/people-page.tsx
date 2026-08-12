import { useCallback, useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ArrowLeft, Mail, Phone, Search, Users } from 'lucide-react';
import { api } from '@/lib/api';
import type { Hackathon, Person } from '@/lib/types';
import { cn, fmtDate, sourceLabelOf } from '@/lib/utils';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { DeadlineChip } from '@/components/deadline-chip';
import { fadeUp, stagger } from '@/motion/config';

export function PeoplePage() {
  const [people, setPeople] = useState<Person[] | null>(null);
  const [q, setQ] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<Person | null>(null);
  const [personHacks, setPersonHacks] = useState<(Hackathon & { role: string | null })[] | null>(null);
  const [loadingPerson, setLoadingPerson] = useState(false);

  const load = useCallback(async (query = '') => {
    setPeople(null);
    setError(null);
    try {
      setPeople(await api.people(query || undefined));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load people');
    }
  }, []);

  useEffect(() => {
    void load(q.trim());
  }, [q, load]);

  const openPerson = async (p: Person) => {
    setSelected(p);
    setPersonHacks(null);
    setLoadingPerson(true);
    try {
      setPersonHacks(await api.personHackathons(p.id));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load person');
    } finally {
      setLoadingPerson(false);
    }
  };

  const sorted = useMemo(
    () => people?.slice().sort((a, b) => b.hackathon_count - a.hackathon_count) ?? [],
    [people],
  );

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-ink">People</h1>
        <p className="text-sm text-ink-2">Everyone you've teamed up with — tap a person to see every hackathon you share.</p>
      </header>

      <div className="relative">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-3" />
        <Input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search people…"
          className="pl-9"
          aria-label="Search people"
        />
      </div>

      {people === null ? (
        <div className="space-y-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-16 rounded-lg" />
          ))}
        </div>
      ) : error ? (
        <p className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">{error}</p>
      ) : sorted.length === 0 ? (
        <div className="rounded-lg border border-dashed border-border p-10 text-center">
          <Users className="mx-auto h-6 w-6 text-ink-3" />
          <p className="mt-2 text-sm font-medium text-ink">No people yet</p>
          <p className="mt-1 text-xs text-ink-2">Add teammates on any hackathon's detail page and they'll appear here.</p>
        </div>
      ) : (
        <motion.ul variants={stagger(0.03)} initial="hidden" animate="visible" className="space-y-1.5">
          <AnimatePresence>
            {sorted.map((p) => (
              <motion.li key={p.id} variants={fadeUp} layout="position">
                <button
                  type="button"
                  onClick={() => openPerson(p)}
                  className="flex w-full items-center gap-3 rounded-lg border border-border bg-card px-3 py-2.5 text-left transition-colors hover:bg-secondary/60"
                >
                  <Avatar className="h-10 w-10">
                    <AvatarFallback>{p.name.charAt(0).toUpperCase()}</AvatarFallback>
                  </Avatar>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-ink">{p.name}</p>
                    <p className="truncate text-xs text-ink-2">
                      {p.hackathon_count} hackathon{p.hackathon_count === 1 ? '' : 's'}
                    </p>
                  </div>
                  {p.contact && (
                    <span className="hidden text-xs text-ink-3 sm:block">
                      {/^[\w.+-]+@/.test(p.contact) ? <Mail className="h-3.5 w-3.5" /> : <Phone className="h-3.5 w-3.5" />}
                    </span>
                  )}
                  <Badge variant="outline" className="shrink-0">{p.hackathon_count}</Badge>
                </button>
              </motion.li>
            ))}
          </AnimatePresence>
        </motion.ul>
      )}

      {/* Person detail sheet */}
      <AnimatePresence>
        {selected && (
          <motion.section
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 16 }}
            className="space-y-3 border-t border-border pt-4"
          >
            <div className="flex items-center justify-between">
              <Button variant="ghost" size="sm" onClick={() => setSelected(null)}>
                <ArrowLeft className="h-4 w-4" /> Back
              </Button>
              <div className="flex items-center gap-2">
                <Avatar className="h-8 w-8">
                  <AvatarFallback>{selected.name.charAt(0).toUpperCase()}</AvatarFallback>
                </Avatar>
                <div>
                  <p className="text-sm font-semibold text-ink">{selected.name}</p>
                  <p className="text-xs text-ink-2">{selected.contact ?? 'No contact'}</p>
                </div>
              </div>
            </div>

            {loadingPerson ? (
              <div className="space-y-2">
                {Array.from({ length: 2 }).map((_, i) => (
                  <Skeleton key={i} className="h-16 rounded-lg" />
                ))}
              </div>
            ) : (personHacks ?? []).length === 0 ? (
              <p className="rounded-lg border border-dashed border-border p-6 text-center text-sm text-ink-2">
                Not on any tracked hackathon yet.
              </p>
            ) : (
              <ul className="space-y-1.5">
                <AnimatePresence>
                  {personHacks!.map((h, i) => (
                    <motion.li
                      key={h.id}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: i * 0.04 }}
                      className="flex items-center justify-between gap-3 rounded-lg border border-border bg-card px-3 py-2.5"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-ink">{h.title}</p>
                        <p className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs">
                          <span className="uppercase text-ink-3">{sourceLabelOf(h.source)}</span>
                          {h.role && (
                            <span className="rounded bg-secondary px-1.5 py-0.5 text-[10px] font-medium text-ink-1">
                              {h.role}
                            </span>
                          )}
                          <span className={cn('text-ink-2')}>{h.start_date ? fmtDate(h.start_date) : ''}</span>
                        </p>
                      </div>
                      <DeadlineChip
                        kind={h.submission_deadline ? 'submission' : h.registration_deadline ? 'registration' : 'start'}
                        label={h.submission_deadline ? 'Submit' : h.registration_deadline ? 'Register' : 'Starts'}
                      />
                    </motion.li>
                  ))}
                </AnimatePresence>
              </ul>
            )}
          </motion.section>
        )}
      </AnimatePresence>
    </div>
  );
}