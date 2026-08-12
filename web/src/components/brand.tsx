import { cn } from '@/lib/utils';

/** The brand mark — a 4-pip calendar glyph (reg/sub/start + brand). */
export function Brand({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        'grid h-8 w-8 place-items-center rounded-lg bg-brand text-brand-foreground shadow-card',
        className,
      )}
      aria-hidden
    >
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none">
        <rect x="3" y="5" width="18" height="16" rx="3" stroke="currentColor" strokeWidth="1.8" />
        <path d="M3 10h18" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <path d="M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <circle cx="8.5" cy="14.5" r="1.4" fill="hsl(var(--background))" />
        <circle cx="12.5" cy="14.5" r="1.4" fill="hsl(var(--background))" />
        <circle cx="16.5" cy="14.5" r="1.4" fill="hsl(var(--background))" />
      </svg>
    </div>
  );
}