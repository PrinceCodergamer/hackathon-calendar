import { cn } from '@/lib/utils';
import type { CalendarEvent } from '@/lib/types';

const KIND_STYLES: Record<string, { dot: string; text: string; label: string }> = {
  registration: { dot: 'chip-dot--reg', text: 'text-reg', label: 'Register by' },
  submission: { dot: 'chip-dot--sub', text: 'text-sub', label: 'Submit by' },
  start: { dot: 'chip-dot--start', text: 'text-launch', label: 'Starts' },
};

interface Props {
  kind: string;
  label?: string;
  className?: string;
}

export function DeadlineChip({ kind, label, className }: Props) {
  const s = KIND_STYLES[kind] ?? KIND_STYLES.registration;
  return (
    <span className={cn('inline-flex items-center gap-1.5 text-xs font-medium', s.text, className)}>
      <span className={cn('chip-dot', s.dot)} />
      {label ?? s.label}
    </span>
  );
}

export function kindOfEvent(e: Pick<CalendarEvent, 'kind' | 'kind_label'>): CalendarEvent['kind'] {
  return e.kind;
}