import { useRef, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Check, CheckCircle2, CloudUpload, Loader2, RefreshCw, XCircle } from 'lucide-react';
import { api } from '@/lib/api';
import type { HackathonSource, SyncReport, SyncReportItem } from '@/lib/types';
import { cn, sourceLabel } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { fadeUp, stagger } from '@/motion/config';
import { toast } from 'sonner';

const SOURCES: HackathonSource[] = ['unstop', 'devfolio', 'devpost', 'commudle'];

/** One upload-and-sync row per source. */
export function ConnectPage() {
  const [files, setFiles] = useState<Partial<Record<HackathonSource, string>>>({});
  const [syncing, setSyncing] = useState<HackathonSource | null>(null);
  const [reports, setReports] = useState<Partial<Record<HackathonSource, SyncReport>>>({});
  const [refreshing, setRefreshing] = useState(false);
  const inputRef = useRef<Record<string, HTMLInputElement | null>>({});

  const onPick = (source: HackathonSource, f: File | null) => {
    if (!f) return;
    setFiles((prev) => ({ ...prev, [source]: f.name }));
    // auto-upload as soon as a file is picked
    void upload(source, f);
  };

  const upload = async (source: HackathonSource, file: File) => {
    try {
      const res = await api.uploadSession(source, file);
      toast.success(`${sourceLabel[source]}: ${res.bytes.toLocaleString()} bytes stored`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Upload failed');
    }
  };

  const sync = async (source: HackathonSource) => {
    setSyncing(source);
    try {
      const report = await api.syncSession(source);
      setReports((prev) => ({ ...prev, [source]: report }));
      if (report.error) {
        toast.error(report.error);
      } else {
        toast.success(`Synced ${report.matched.length} registration${report.matched.length === 1 ? '' : 's'}`);
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Sync failed');
    } finally {
      setSyncing(null);
    }
  };

  const refreshAll = async () => {
    setRefreshing(true);
    try {
      const res = await api.refresh();
      const total = Object.values(res.counts).reduce((a, b) => a + b, 0);
      toast.success(`Discovery refresh done — ${total} hackathons`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Refresh failed');
    } finally {
      setRefreshing(false);
    }
  };

  return (
    <div className="space-y-4">
      <header className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">Connect</h1>
          <p className="text-sm text-ink-2">
            Platform sessions never live in the cloud — capture one on your PC, upload it here, then sync registrations headless.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={refreshAll} disabled={refreshing} className="shrink-0">
          {refreshing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />}
          Refresh
        </Button>
      </header>

      <motion.div variants={stagger(0.05)} initial="hidden" animate="visible" className="space-y-3">
        {SOURCES.map((source) => (
          <motion.section
            key={source}
            variants={fadeUp}
            className="rounded-lg border border-border bg-card p-4"
          >
            <div className="flex items-center justify-between gap-3">
              <div>
                <h2 className="flex items-center gap-2 text-sm font-semibold text-ink">
                  {sourceLabel[source]}
                  <Badge variant="outline" className="uppercase">{source}</Badge>
                </h2>
                <p className="mt-0.5 text-xs text-ink-2">
                  {files[source]
                    ? `Loaded ${files[source]} — ready to sync.`
                    : 'Upload a Playwright storage_state JSON captured on your PC.'}
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <input
                  ref={(el) => void (inputRef.current[source] = el)}
                  type="file"
                  accept=".json,application/json"
                  className="hidden"
                  onChange={(e) => onPick(source, e.target.files?.[0] ?? null)}
                  aria-label={`Upload session for ${sourceLabel[source]}`}
                />
                <Button variant="ghost" size="sm" onClick={() => inputRef.current[source]?.click()}>
                  <CloudUpload className="h-3.5 w-3.5" /> Upload
                </Button>
                <Button
                  variant="brand"
                  size="sm"
                  onClick={() => sync(source)}
                  disabled={syncing === source || !files[source]}
                >
                  {syncing === source ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Check className="h-3.5 w-3.5" />}
                  Sync
                </Button>
              </div>
            </div>

            <AnimatePresence>
              {reports[source] && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="overflow-hidden"
                >
                  <div className="mt-3 grid gap-2 sm:grid-cols-2">
                    <ReportList title="Matched registrations" items={reports[source]!.matched} tone="ok" />
                    <ReportList title="Unmatched" items={reports[source]!.unmatched} tone="warn" />
                  </div>
                  <p className="mt-2 text-[11px] text-ink-3">
                    {reports[source]!.pages_visited} pages visited{reports[source]!.error ? ` · ${reports[source]!.error}` : ''}
                  </p>
                </motion.div>
              )}
            </AnimatePresence>
          </motion.section>
        ))}
      </motion.div>

      <div className="rounded-lg border border-dashed border-border bg-secondary/40 p-4 text-xs leading-relaxed text-ink-2">
        <p className="font-medium text-ink">How the PC → cloud capture works</p>
        <ol className="mt-2 list-inside list-decimal space-y-1">
          <li>On your PC: <code className="rounded bg-background px-1 py-0.5 font-mono">uv run python scripts/capture_session.py --source unstop</code></li>
          <li>Log in as you normally would in the headed browser.</li>
          <li>Upload the saved <code className="rounded bg-background px-1 py-0.5 font-mono">sessions/unstop.json</code> here.</li>
          <li>Hit <strong>Sync</strong> — the cloud replays it headless and marks your registrations on the calendar.</li>
        </ol>
      </div>
    </div>
  );
}

function ReportList({ title, items, tone }: { title: string; items: SyncReportItem[]; tone: 'ok' | 'warn' }) {
  if (items.length === 0) {
    return (
      <div className={cn('rounded-md border p-2.5 text-xs', tone === 'ok' ? 'border-border' : 'border-border/60')}>
        <p className="font-medium text-ink">{title}</p>
        <p className="mt-1 text-ink-3">None</p>
      </div>
    );
  }
  return (
    <div className="rounded-md border border-border p-2.5 text-xs">
      <p className={cn('flex items-center gap-1.5 font-medium', tone === 'ok' ? 'text-launch' : 'text-reg')}>
        {tone === 'ok' ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}
        {title} · {items.length}
      </p>
      <ul className="mt-1.5 space-y-1">
        {items.slice(0, 6).map((it, i) => (
          <li key={i}>
            <a href={it.url} target="_blank" rel="noreferrer" className="line-clamp-1 text-ink-2 hover:text-ink hover:underline">
              {it.title}
            </a>
          </li>
        ))}
        {items.length > 6 && <li className="text-ink-3">…and {items.length - 6} more</li>}
      </ul>
    </div>
  );
}