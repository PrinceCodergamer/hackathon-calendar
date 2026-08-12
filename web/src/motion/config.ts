/**
 * Motion (Framer Motion) — design language for the whole app.
 * One source of truth for easing / spring / stagger presets so no
 * per-component magic numbers appear anywhere (per motion skill).
 */
import type { Variants, Transition } from 'framer-motion';

export const EASE = {
  standard: [0.4, 0, 0.2, 1] as const,
  spring: [0.34, 1.56, 0.64, 1] as const,
  cinema: [0.22, 1, 0.36, 1] as const,
};

export const DUR = {
  fast: 0.15,
  base: 0.3,
  slow: 0.5,
  xslow: 0.8,
};

export const spring: Transition = {
  type: 'spring',
  stiffness: 380,
  damping: 28,
  mass: 0.8,
};

export const springSoft: Transition = {
  type: 'spring',
  stiffness: 200,
  damping: 30,
  mass: 1,
};

export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 12 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: DUR.base, ease: EASE.cinema },
  },
};

export const fadeIn: Variants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { duration: DUR.base, ease: EASE.standard } },
};

export const scaleIn: Variants = {
  hidden: { opacity: 0, scale: 0.96 },
  visible: {
    opacity: 1,
    scale: 1,
    transition: { duration: DUR.base, ease: EASE.spring },
  },
};

export const riseIn: Variants = {
  hidden: { opacity: 0, y: 14 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: DUR.slow, ease: EASE.cinema },
  },
};

/** Parent + children stagger  (children set `variants={fadeUp}`). */
export const stagger = (delay = 0.05, delayChildren = 0): Variants => ({
  hidden: {},
  visible: {
    transition: { staggerChildren: delay, delayChildren, ease: EASE.standard },
  },
});

export const pressTone = {
  whileHover: { scale: 1.02 },
  whileTap: { scale: 0.96 },
  transition: springSoft,
} as const;