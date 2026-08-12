# Hackathon Calendar — Design System

Two hand-tuned themes in one token layer, built against the `awesome-design-md`
references:

- **Dark → Linear** (`#0b0b10` canvas, a single lavender `#5e6ad2` accent, 4-step
  surface ladder carried by hairlines, **no drop shadows**).
- **Light → Cal.com** (white canvas, near-black `#111` ink, black primary CTA,
  soft hairline cards, restrained accent).

One `.dark` class on `<html>` flips the whole system. Every color is an HSL
triplet in `src/index.css`; Tailwind reads them through `tailwind.config.ts`.
Nothing is hard-coded in components.

## Tokens

| Token | Dark (Linear) | Light (Cal.com) | Purpose |
|-------|---------------|-----------------|---------|
| `--background` | `240 9% 4%` | `0 0% 100%` | page canvas |
| `--foreground` | `216 6% 97%` | `0 0% 7%` | primary text |
| `--primary` | `236 60% 60%` | `0 0% 7%` | CTAs — lavender (dark) / black (light) |
| `--brand` | `236 60% 60%` | `235 55% 60%` | the single accent, both themes |
| `--secondary` | `240 4% 9%` | `0 0% 96%` | soft fills / pills |
| `--border` | `240 5% 15%` | `220 13% 91%` | hairlines |
| `--reg` | `0 84% 66%` | `0 84% 56%` | registration deadline |
| `--sub` | `217 91% 70%` | `217 91% 52%` | submission deadline |
| `--start` | `160 84% 60%` | `160 84% 35%` | start date |
| `--ink` / `--ink-1/2/3` | `216 6% 97%` ladder | `0 0% 11%` ladder | text ramp |
| `--surface` / `--surface-1/2/3` | charcoal ladder | warm grays | elevation (dark only uses it) |

Tailwind aliases: `text-ink`, `text-ink-1/2/3`, `bg-surface-1`, `text-reg`,
`text-sub`, `text-launch` (renamed from `start` to dodge the core
`text-start` text-align utility), `shadow-card` / `shadow-card-hover`.

## Motion tokens

One scale, no per-component magic numbers (`src/motion/config.ts`):

- `--dur-fast 150ms` / `base 300ms` / `slow 500ms` / `xslow 800ms`
- `--ease-standard` (0.4,0,0.2,1), `--ease-spring` (0.34,1.56,0.64,1), cinema (0.22,1,0.36,1)
- Presets: `spring`, `springSoft`, `fadeUp`, `fadeIn`, `scaleIn`, `riseIn`, `stagger()`

**System motion-reduction** is respected globally (`prefers-reduced-motion` in
`index.css` kills animation/transition durations), and Lenis smooth-scroll stands
down on reduced-motion + coarse pointers.

## Type & shape

- Inter, tight display tracking; `font-feature-settings: cv02/cv03/cv04`.
- Radius ladder 8px base (`--radius`), ± 2/4/8/12 via Tailwind `rounded-*`.
- 4px spacing base; 6/8/12/16 px practical rhythm on cards.

## Components

- **App shell** — sticky top bar + spring-animated `layoutId` tab pill on mobile.
- **Calendar** — Monday-first 42-cell grid; day cells carry colored chips
  (🔴 reg / 🔵 sub / 🟢 start), today ringed in `--brand`; tap → day sheet →
  shared-element dialog.
- **Hackathon card** — `layout="position"`, stagger-in, hover lift, deadline
  chips, urgent countdown pulse, "✓ Registered" badge.
- **Detail dialog** — `layoutId` hero transition from the card; 3-stat deadline
  grid, prizes, teammates CRUD + Auto-find, Track toggle.
- **Discover** — status pills with `layoutId` indicator, debounced search,
  per-source filter chips, 2-col card grid.
- **People** — shared contact list, person sheet with per-hackathon role badges.
- **Connect** — per-source upload + sync report cards, PC→cloud explainer.
- **Settings** — theme segmented control (Light/Dark/System), reminder lead,
  connection status, sign-out.

## Accessibility

2px brand `:focus-visible` ring, AA ink contrast in both themes, `aria-selected`
on pills, `role="radiogroup"` on segmented controls, reduced-motion kill-switch.
