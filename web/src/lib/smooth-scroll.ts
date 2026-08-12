import { useEffect } from 'react';
import Lenis from 'lenis';

/**
 * Lenis smooth-scroll (desktop, additive only).
 * - Stands down when prefers-reduced-motion is set, and on touch devices
 *   (natural touch scroll stays — mobile users never pay for desktop chrome).
 * - Lenis is driven by its own requestAnimationFrame loop — no GSAP in the
 *   critical path (the ~70 KB gsap/ScrollTrigger bundle was only ever used as
 *   a ticker here, never for actual ScrollTrigger animations).
 * - The instance is exposed via registerLenis for programmatic scrollTo.
 */
let shared: { current: Lenis | null } = { current: null };

export function registerLenis(lenis: Lenis | null) {
  shared.current = lenis;
}

export function useSmoothScroll() {
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const coarse = window.matchMedia('(pointer: coarse)').matches;
    if (reduced || coarse) return;

    const lenis = new Lenis({ lerp: 0.12, wheelMultiplier: 1, smoothWheel: true });
    registerLenis(lenis);

    let raf = 0;
    const loop = (time: number) => {
      lenis.raf(time);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(raf);
      lenis.destroy();
      registerLenis(null);
    };
  }, []);
}

/** Scroll to an element/selector — through Lenis when active, else native. */
export function scrollToSmooth(target: string | HTMLElement) {
  const el = typeof target === 'string' ? document.querySelector(target) : target;
  if (!el) return;
  if (shared.current) {
    shared.current.scrollTo(el as HTMLElement, { offset: 0 });
  } else {
    (el as HTMLElement).scrollIntoView({ behavior: 'smooth' });
  }
}
