import { useEffect } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { SignedIn, SignedOut, SignIn, useAuth } from '@clerk/clerk-react';
import { motion } from 'framer-motion';
import { AppShell } from '@/components/app-shell';
import { Brand } from '@/components/brand';
import { CalendarPage } from '@/pages/calendar-page';
import { DiscoverPage } from '@/pages/discover-page';
import { PeoplePage } from '@/pages/people-page';
import { ConnectPage } from '@/pages/connect-page';
import { SettingsPage } from '@/pages/settings-page';
import { setAuthToken } from '@/lib/api';
import { fadeUp, stagger } from '@/motion/config';

/** Attaches the Clerk session token to the API client on every change. */
function TokenSync() {
  const { getToken } = useAuth();
  useEffect(() => {
    let alive = true;
    void getToken()
      .then((t) => {
        if (alive) setAuthToken(t ?? null);
      })
      .catch(() => {
        if (alive) setAuthToken(null);
      });
    return () => {
      alive = false;
    };
  }, [getToken]);
  return null;
}

function SignInGate() {
  return (
    <div className="flex min-h-dvh items-center justify-center bg-canvas px-6 py-12">
      <motion.div variants={stagger(0.08)} initial="hidden" animate="visible" className="w-full max-w-sm">
        <motion.div variants={fadeUp} className="mb-8 flex flex-col items-center gap-3 text-center">
          <Brand />
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-ink">Hackathon Calendar</h1>
            <p className="mt-1 text-sm text-ink-2">Every deadline, every teammate — in one place.</p>
          </div>
        </motion.div>
        <motion.div variants={fadeUp} className="rounded-lg border border-border bg-card p-2 shadow-card">
          <SignIn
            appearance={{
              elements: {
                cardBox: 'shadow-none',
                rootBox: 'w-full',
                socialButtonsBlockButton: 'rounded-md border-border bg-background',
              },
            }}
          />
        </motion.div>
      </motion.div>
    </div>
  );
}

export function App() {
  return (
    <>
      <TokenSync />
      <SignedIn>
        <Routes>
          <Route element={<AppShell />}>
            <Route path="/" element={<CalendarPage />} />
            <Route path="/discover" element={<DiscoverPage />} />
            <Route path="/people" element={<PeoplePage />} />
            <Route path="/connect" element={<ConnectPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </SignedIn>
      <SignedOut>
        <SignInGate />
      </SignedOut>
    </>
  );
}