import { useCallback, useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Bookmark, BookmarkCheck, CheckCircle2, Circle, Clock3, ExternalLink, Loader2, MapPin, Sparkles, Trophy, UserPlus, X } from 'lucide-react';
import { api } from '@/lib/api';
import type { Hackathon, HackathonDetail, Teammate } from '@/lib/types';
import { fmtDate, fmtDateTime, sourceLabelOf, capitalize } from '@/lib/utils';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Separator } from '@/components/ui/separator';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { DeadlineChip } from './deadline-chip';
import { springSoft } from '@/motion/config';
import { toast } from 'sonner';

interface Props {
  hack: Hackathon | null;
  onClose: () => void;
}

export function DetailDialog({ hack, onClose }: Props) {
  const [detail, setDetail] = useState<HackathonDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [name, setName] = useState('');
  const [contact, setContact] = useState('');
  const [role, setRole] = useState('');
  const [scraping, setScraping] = useState(false);

  useEffect(() => {
    if (!hack) {
      setDetail(null);
      return;
    }
    setLoading(true);
    api
      .hackathon(hack.id)
      .then(setDetail)
      .catch(() => toast.error('Could not load detail'))
      .finally(() => setLoading(false));
  }, [hack]);

  const addTeammate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!hack || !name.trim()) return;
    try {
      await api.addTeammate(hack.id, { name: name.trim(), contact: contact.trim() || undefined, role: role.trim() || undefined });
      toast.success('Teammate added');
      setName('');
      setContact('');
      setRole('');
      setDetail(await api.hackathon(hack.id));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to add teammate');
    }
  };

  const removeTeammate = async (personId: number) => {
    if (!hack) return;
    try {
      await api.removeTeammate(hack.id, personId);
      toast.success('Teammate removed');
      setDetail(await api.hackathon(hack.id));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not remove teammate');
    }
  };

  const autoFind = async () => {
    if (!hack) return;
    setScraping(true);
    try {
      const res = await api.scrapeTeam(hack.id);
      toast.success(`Found ${res.found.length} teammate${res.found.length === 1 ? '' : 's'}`);
      setDetail(await api.hackathon(hack.id));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not scrape team');
    } finally {
      setScraping(false);
    }
  };

  const toggleTracked = useCallback(async () => {
    if (!hack || !detail) return;
    const next = !detail.tracked;
    try {
      // Track = bookmark + reminders, NOT a participation claim (registered stays
      // untouched, so unsubscribing only clears tracked).
      if (next) await api.subscribe(hack.id, false);
      else await api.unsubscribe(hack.id);
      setDetail({ ...detail, tracked: next, registered: next ? detail.registered : false });
      toast.success(next ? 'Tracked — reminders on' : 'Untracked');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not update tracking');
    }
  }, [hack, detail]);

  const toggleRegistered = useCallback(async () => {
    if (!hack || !detail) return;
    const next = !detail.registered;
    try {
      // "Mark registered" is the only thing that puts a hackathon in the
      // Participated filter / counts. Track implicitly when marking.
      await api.subscribe(hack.id, next);
      setDetail({ ...detail, registered: next, tracked: next ? true : detail.tracked });
      toast.success(next ? 'Marked as registered' : 'Unmarked as registered');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Could not update registration');
    }
  }, [hack, detail]);

  const teams = detail?.teammates ?? [];

  return (
    <Dialog open={Boolean(hack)} onOpenChange={(o) => !o && onClose()}>
      <AnimatePresence>
        {hack && (
          <DialogContent className="max-h-[88dvh] overflow-y-auto sm:max-w-lg">
            <motion.div layoutId={`hack-hero-${hack.id}`} transition={springSoft}>
              <DialogHeader>
                <div className="flex items-center gap-2">
                  <Badge variant="outline" className="uppercase">{sourceLabelOf(hack.source)}</Badge>
                  {hack.mode && <Badge variant="outline">{capitalize(hack.mode)}</Badge>}
                  {hack.registered && <Badge variant="brand">✓ Registered</Badge>}
                </div>
                <DialogTitle className="mt-2 text-xl leading-tight">{hack.title}</DialogTitle>
                <DialogDescription className="flex flex-wrap items-center gap-x-3 gap-y-1">
                  {hack.location && (
                    <span className="inline-flex items-center gap-1"><MapPin className="h-3.5 w-3.5" />{hack.location}</span>
                  )}
                  {hack.start_date && (
                    <span className="inline-flex items-center gap-1"><Clock3 className="h-3.5 w-3.5" />{fmtDate(hack.start_date)}</span>
                  )}
                </DialogDescription>
              </DialogHeader>

              <div className="grid grid-cols-3 gap-2">
                <Stat label="Register" value={hack.registration_deadline ? fmtDateTime(hack.registration_deadline) : '—'} tone="reg" />
                <Stat label="Submit" value={hack.submission_deadline ? fmtDateTime(hack.submission_deadline) : '—'} tone="sub" />
                <Stat label="Starts" value={hack.start_date ? fmtDate(hack.start_date) : '—'} tone="start" />
              </div>

              {hack.prizes && (
                <div className="mt-3 rounded-md bg-secondary p-3 text-sm text-ink">
                  <span className="inline-flex items-center gap-1.5 font-medium"><Trophy className="h-4 w-4" />Prizes</span>
                  <p className="mt-1 text-ink-1">{typeof hack.prizes === 'string' ? hack.prizes : hack.prizes.join(' · ')}</p>
                </div>
              )}

              <Separator className="my-4" />

              {/* Teammates */}
              <div className="flex items-center justify-between">
                <h4 className="text-sm font-semibold text-ink">Teammates</h4>
                <Button type="button" variant="ghost" size="sm" onClick={autoFind} disabled={scraping}>
                  {scraping ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
                  Auto-find
                </Button>
              </div>

              {teams.length > 0 ? (
                <ul className="mt-2 space-y-1.5">
                  {teams.map((t) => (
                    <TeammateRow key={t.person_id} t={t} onRemove={() => removeTeammate(t.person_id)} />
                  ))}
                </ul>
              ) : (
                <p className="mt-2 rounded-md border border-dashed border-border p-3 text-center text-xs text-ink-2">
                  No teammates yet — add them below or let Auto-find scrape them.
                </p>
              )}

              <form onSubmit={addTeammate} className="mt-3 space-y-2">
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-4">
                  <Input placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} className="sm:col-span-2" />
                  <Input placeholder="Contact (optional)" value={contact} onChange={(e) => setContact(e.target.value)} />
                  <Input placeholder="Role (optional)" value={role} onChange={(e) => setRole(e.target.value)} />
                </div>
                <Button type="submit" size="sm" className="w-full gap-1" disabled={!name.trim()}>
                  <UserPlus className="h-3.5 w-3.5" /> Add teammate
                </Button>
              </form>

              <DialogFooter className="mt-4 gap-2 sm:justify-between">
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    variant={detail?.tracked ? 'brand' : 'outline'}
                    size="sm"
                    onClick={toggleTracked}
                    disabled={!detail || loading}
                    className="gap-1.5"
                  >
                    {detail?.tracked ? <BookmarkCheck className="h-3.5 w-3.5" /> : <Bookmark className="h-3.5 w-3.5" />}
                    {detail?.tracked ? 'Tracked' : 'Track'}
                  </Button>
                  <Button
                    type="button"
                    variant={detail?.registered ? 'brand' : 'outline'}
                    size="sm"
                    onClick={toggleRegistered}
                    disabled={!detail || loading}
                    className="gap-1.5"
                  >
                    {detail?.registered ? <CheckCircle2 className="h-3.5 w-3.5" /> : <Circle className="h-3.5 w-3.5" />}
                    {detail?.registered ? 'Registered' : 'Mark registered'}
                  </Button>
                  <Button asChild variant="outline" size="sm">
                    <a href={hack.url} target="_blank" rel="noreferrer">
                      <ExternalLink className="h-3.5 w-3.5" /> Open site
                    </a>
                  </Button>
                  {hack.problem_statement_url && (
                    <Button asChild variant="ghost" size="sm">
                      <a href={hack.problem_statement_url} target="_blank" rel="noreferrer">Problem statement</a>
                    </Button>
                  )}
                </div>
              </DialogFooter>
            </motion.div>
          </DialogContent>
        )}
      </AnimatePresence>
    </Dialog>
  );
}

function Stat({ label, value, tone }: { label: string; value: string; tone: 'reg' | 'sub' | 'start' }) {
  return (
    <div className="rounded-md border border-border bg-background p-2.5">
      <DeadlineChip kind={tone} label={label} />
      <p className="mt-1 text-[11px] leading-tight text-ink-1">{value}</p>
    </div>
  );
}

function TeammateRow({ t, onRemove }: { t: Teammate; onRemove: () => void }) {
  return (
    <motion.li
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.95 }}
      className="flex items-center justify-between rounded-md border border-border bg-background px-2.5 py-2"
    >
      <div className="flex items-center gap-2.5">
        <Avatar className="h-7 w-7">
          <AvatarFallback>{t.name.charAt(0).toUpperCase()}</AvatarFallback>
        </Avatar>
        <div className="min-w-0">
          <p className="truncate text-sm font-medium text-ink">{t.name}</p>
          <p className="truncate text-[11px] text-ink-2">
            {t.role && <span>{t.role}</span>}
            {t.role && t.contact && ' · '}
            {t.contact}
          </p>
        </div>
      </div>
      <button
        type="button"
        onClick={onRemove}
        aria-label={`Remove ${t.name}`}
        className="rounded p-1 text-ink-3 transition-colors hover:text-destructive"
      >
        <X className="h-3.5 w-3.5" />
      </button>
    </motion.li>
  );
}