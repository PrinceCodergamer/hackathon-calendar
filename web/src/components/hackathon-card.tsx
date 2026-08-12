import { motion } from 'framer-motion';
import { Trophy } from 'lucide-react';
import type { Hackathon } from '@/lib/types';
import { capitalize, daysLeft, fmtDate, fmtDateTime, sourceLabelOf } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { DeadlineChip } from './deadline-chip';

interface Props {
  hack: Hackathon;
  onClick?: (h: Hackathon) => void;
  index?: number;
}

/** The canonical hackathon card — Discover + the month-grid day list. */
export function HackathonCard({ hack, onClick, index = 0 }: Props) {
  const regDays = daysLeft(hack.registration_deadline);
  const urgent = regDays !== null && regDays <= 3;

  return (
    <motion.button
      type="button"
      layout="position"
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.96 }}
      transition={{ delay: index * 0.04, duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
      onClick={() => onClick?.(hack)}
      whileHover={{ y: -2 }}
      whileTap={{ scale: 0.98 }}
      className="group relative flex w-full flex-col gap-2.5 rounded-lg border border-border bg-card p-4 text-left shadow-card transition-shadow hover:shadow-card-hover"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="line-clamp-2 text-sm font-medium leading-snug text-ink">{hack.title}</p>
          <p className="mt-1 text-xs text-ink-2">
            {capitalize(fmtDate(hack.start_date))}
            {hack.location ? ` · ${hack.location}` : ''}
          </p>
        </div>
        <Badge variant="outline" className="shrink-0 uppercase">
          {sourceLabelOf(hack.source)}
        </Badge>
      </div>

      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 text-xs">
        {hack.registration_deadline && (
          <DeadlineChip
            kind="registration"
            label={`Register by ${fmtDateTime(hack.registration_deadline, undefined, { year: undefined })}`}
          />
        )}
        {hack.submission_deadline && (
          <DeadlineChip
            kind="submission"
            label={`Submit by ${fmtDateTime(hack.submission_deadline, undefined, { year: undefined })}`}
          />
        )}
        {hack.start_date && <DeadlineChip kind="start" label={fmtDate(hack.start_date)} />}
      </div>

      <div className="flex items-center justify-between border-t border-border/60 pt-2 text-xs text-ink-1">
        <div className="flex items-center gap-2 min-w-0">
          {hack.prizes && (
            <span className="inline-flex min-w-0 items-center gap-1">
              <Trophy className="h-3.5 w-3.5 shrink-0 text-ink-2" />
              <span className="truncate">{typeof hack.prizes === 'string' ? hack.prizes : hack.prizes[0]}</span>
            </span>
          )}
          {hack.mode && <span className="shrink-0">· {capitalize(hack.mode)}</span>}
        </div>
        {urgent && regDays !== null && (
          <span className="shrink-0 font-semibold text-reg animate-pulse-soft">
            {regDays === 0 ? 'Today' : `${regDays}d left`}
          </span>
        )}
      </div>

      {hack.registered && (
        <span className="absolute right-4 top-3 inline-flex items-center rounded-full bg-brand px-2 py-0.5 text-[10px] font-semibold text-brand-foreground shadow-card">
          ✓ Registered
        </span>
      )}
    </motion.button>
  );
}