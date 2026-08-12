import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { ClerkProvider } from '@clerk/clerk-react';
import { Toaster } from 'sonner';
import { registerSW } from 'virtual:pwa-register';
import { ThemeProvider } from '@/components/theme-provider';
import { App } from './App';
import { useSmoothScroll } from '@/lib/smooth-scroll';
import './index.css';

// Register the service worker so the PWA is actually installable + caches the
// shell for offline. `immediate` skips the waiting phase (autoUpdate config).
registerSW({ immediate: true });

const PUBLISHABLE_KEY = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY;

function Boot() {
  useSmoothScroll();
  return <App />;
}

function Root() {
  if (!PUBLISHABLE_KEY) {
    return (
      <div className="flex min-h-dvh items-center justify-center bg-canvas px-6 text-center">
        <div className="max-w-sm">
          <h1 className="text-lg font-semibold text-ink">Missing Clerk key</h1>
          <p className="mt-2 text-sm text-ink-2">
            Set <code className="rounded bg-secondary px-1.5 py-0.5">VITE_CLERK_PUBLISHABLE_KEY</code> in <code className="rounded bg-secondary px-1.5 py-0.5">web/.env</code> to sign in.
          </p>
        </div>
      </div>
    );
  }

  return (
    <ClerkProvider publishableKey={PUBLISHABLE_KEY} afterSignOutUrl="/">
      <ThemeProvider>
        <BrowserRouter>
          <Boot />
        </BrowserRouter>
        <Toaster position="bottom-center" richColors theme="system" />
      </ThemeProvider>
    </ClerkProvider>
  );
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Root />
  </StrictMode>,
);
