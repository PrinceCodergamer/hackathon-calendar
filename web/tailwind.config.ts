/** @type {import('tailwindcss').Config} */

// Dual-theme design system.
//  Light → Cal.com (white canvas, #111 ink + black CTA, hairline #e5e7eb)
//  Dark  → Linear   (#0b0b10 canvas, one lavender #5e6ad2 accent, surface ladder + hairlines)
// CSS vars are defined in src/index.css (hsl triplets, standard shadcn/ui pattern);
// Tailwind reads them so dark mode is a single `.dark` class flip.

const brand = {
  DEFAULT: 'hsl(var(--brand))',
  foreground: 'hsl(var(--brand-foreground))',
  hover: 'hsl(var(--brand-hover))',
  soft: 'hsl(var(--brand-soft))',
};

export default {
  darkMode: ['class'],
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    container: {
      center: true,
      padding: '1rem',
      screens: { '2xl': '1200px' },
    },
    extend: {
      colors: {
        background: 'hsl(var(--background))',
        foreground: 'hsl(var(--foreground))',
        card: { DEFAULT: 'hsl(var(--card))', foreground: 'hsl(var(--card-foreground))' },
        popover: { DEFAULT: 'hsl(var(--popover))', foreground: 'hsl(var(--popover-foreground))' },
        primary: { DEFAULT: 'hsl(var(--primary))', foreground: 'hsl(var(--primary-foreground))' },
        secondary: { DEFAULT: 'hsl(var(--secondary))', foreground: 'hsl(var(--secondary-foreground))' },
        muted: { DEFAULT: 'hsl(var(--muted))', foreground: 'hsl(var(--muted-foreground))' },
        accent: { DEFAULT: 'hsl(var(--accent))', foreground: 'hsl(var(--accent-foreground))' },
        destructive: { DEFAULT: 'hsl(var(--destructive))', foreground: 'hsl(var(--destructive-foreground))' },
        border: 'hsl(var(--border))',
        input: 'hsl(var(--input))',
        ring: 'hsl(var(--ring))',
        brand,
        // Semantic deadline colors (registration / submission / start).
        // Key is `launch` — a `start` key would emit `text-start` (color) and
        // collide with Tailwind's core `text-start` (text-align) utility.
        reg: { DEFAULT: 'hsl(var(--reg))', soft: 'hsl(var(--reg-soft))' },
        sub: { DEFAULT: 'hsl(var(--sub))', soft: 'hsl(var(--sub-soft))' },
        launch: { DEFAULT: 'hsl(var(--start))', soft: 'hsl(var(--start-soft))' },
        surface: {
          DEFAULT: 'hsl(var(--surface))',
          1: 'hsl(var(--surface-1))',
          2: 'hsl(var(--surface-2))',
          3: 'hsl(var(--surface-3))',
        },
        ink: {
          DEFAULT: 'hsl(var(--ink))',
          1: 'hsl(var(--ink-1))',
          2: 'hsl(var(--ink-2))',
          3: 'hsl(var(--ink-3))',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        display: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      borderRadius: {
        xs: 'calc(var(--radius) - 4px)',
        sm: 'calc(var(--radius) - 2px)',
        DEFAULT: 'var(--radius)',
        md: 'calc(var(--radius) + 0px)',
        lg: 'calc(var(--radius) + 4px)',
        xl: 'calc(var(--radius) + 8px)',
        '2xl': 'calc(var(--radius) + 12px)',
      },
      boxShadow: {
        card: '0 1px 2px rgb(0 0 0 / 0.04), 0 4px 12px rgb(0 0 0 / 0.05)',
        'card-hover': '0 1px 2px rgb(0 0 0 / 0.04), 0 12px 32px rgb(0 0 0 / 0.10)',
        modal: '0 24px 48px -8px rgb(0 0 0 / 0.25)',
        'focus-ring': '0 0 0 2px hsl(var(--brand) / 0.35)',
      },
      keyframes: {
        'fade-in': {
          from: { opacity: '0' },
          to: { opacity: '1' },
        },
        'fade-up': {
          from: { opacity: '0', transform: 'translateY(8px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        'scale-in': {
          from: { opacity: '0', transform: 'scale(0.96)' },
          to: { opacity: '1', transform: 'scale(1)' },
        },
        shimmer: {
          from: { backgroundPosition: '200% 0' },
          to: { backgroundPosition: '-200% 0' },
        },
        'pulse-soft': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.55' },
        },
      },
      animation: {
        'fade-in': 'fade-in var(--dur-fast) var(--ease-standard) both',
        'fade-up': 'fade-up var(--dur-base) var(--ease-spring) both',
        'scale-in': 'scale-in var(--dur-base) var(--ease-standard) both',
        shimmer: 'shimmer 2.2s linear infinite',
        'pulse-soft': 'pulse-soft 2s ease-in-out infinite',
      },
      transitionDuration: {
        fast: 'var(--dur-fast)',
        base: 'var(--dur-base)',
        slow: 'var(--dur-slow)',
        xslow: 'var(--dur-xslow)',
      },
      transitionTimingFunction: {
        std: 'var(--ease-standard)',
        spring: 'var(--ease-spring)',
      },
    },
  },
  plugins: [require('tailwindcss-animate')],
};