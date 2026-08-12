# 🏆 Hackathon Calendar

Aggregate hackathons from **Devpost, Devfolio, Unstop, Commudle** and get Telegram reminders before registration & submission deadlines — plus alerts when a hackathon you follow publishes a new problem statement or announcement.

## How it works

```
Platforms ──► adapters (src/sources/*) ──► normalized records ──► SQLite (SQLAlchemy)
                                    ▲
                     scheduler (APScheduler) ──► Telegram bot/api ──► you
```

- **Discovery scan** every `DISCOVERY_INTERVAL_MINUTES` (default 6h) pulls live/upcoming hackathons from each enabled source.
- **Daily deadline check** sends reminders `REMINDER_LOOKAHEAD_DAYS` (default 7/3/1/0) before each registration and submission deadline.
- **Announcement diffing** detects new problem statements / news on hackathons you track and notifies only you.

No native mobile app needed — the **Telegram bot is the interface** (cross-platform push).

## Requirements

- Python 3.11+ (tested on 3.13)
- [uv](https://docs.astral.sh/uv/) (fast package/venv manager)
- A Telegram bot token from [@BotFather](https://t.me/BotFather)
- (For Unstop) Playwright Chromium: `uv run playwright install chromium`

## Setup

```bash
uv sync                       # install dependencies
uv run playwright install chromium   # only needed for the Unstow/JS-rendered sources
cp .env.example .env          # then edit .env
```

Fill `.env`:
- `TELEGRAM_BOT_TOKEN=...` — from BotFather
- `ALLOWED_CHAT_IDS=...` — your Telegram user id (message the bot, or ask @userinfobot)

## Run

```bash
uv run python scripts/seed_demo.py   # optional: demo hackathons to test reminders
uv run python scripts/run_scraper.py --source devpost   # optional: test a single source
uv run python scripts/run.py         # start bot + scheduler (long-polling)
```

Talk to the bot:
- `/start` — welcome & status
- `/discover` — latest discovered hackathons (tap **＋ Track**, then **✅ I registered**)
- `/search <keyword>` — search discovered
- `/mytracked` — your tracked list
- `/today` — deadlines in the next 24h

## Source status

| Source  | Adapter | Notes |
|---------|---------|-------|
| Devpost | JSON API          | most reliable, easiest to keep alive |
| Devfolio | reverse-engineered JSON | endpoint churn |
| Unstop | Playwright (JS)     | heaviest; anti-bot |
| Commudle | JSON / SSR scrape  | |

Sources are toggled via `SRC_<NAME>` in `.env`. Scraping terms: we only read public listing data and respect rate limits.

## Deployment (24/7 reminders)

- **Dev:** `uv run python scripts/run.py` — works locally with long-polling (no webhook).
- **Prod:** deploy the repo as one worker (Fly.io / Railway free tier or any always-on box). The same process runs the scraper, scheduler and bot.

---

## Web dashboard (Phase B) — FastAPI + React PWA

A cloud-hosted dashboard on top of the same DB: **calendar / discover / people /
connect / settings** tabs, Clerk sign-in (restricted to your email), teammates
per hackathon, and PC→cloud session sync for marking registrations.

```
Cloud container (Railway/Fly):
  ├─ FastAPI (uvicorn) serves web/dist (React build) + /api/* (Clerk-JWT guarded)
  ├─ APScheduler thread  — discovery + deadline reminders (existing)
  ├─ Telegram bot poller — same process (existing)
  └─ SQLite on a persistent volume
User's PC (rare, manual): scripts/capture_session.py → upload via the Connect tab
```

### Backend

```bash
uv sync
cp .env.example .env        # add the web keys below
uv run uvicorn hackathon_calendar.web.app:app --host 0.0.0.0 --port 8000
```

`.env` additions:

| Key | Purpose |
|-----|---------|
| `CLERK_PUBLISHABLE_KEY` | `pk_…` from Clerk → API Keys (frontend uses the same value as `VITE_CLERK_PUBLISHABLE_KEY`) |
| `CLERK_ISSUER` | `https://<subdomain>.clerk.accounts` — JWT issuer for verification (or derived from the pk key) |
| `WEB_ALLOWED_EMAILS` | your Gmail(s) — backend re-checks the token email (defense in depth) |
| `UPLOAD_TOKEN` | optional shared secret so a script can POST a session without a browser login |
| `SESSIONS_DIR` | where captured sessions live (default `data/sessions`). In Docker set to `/data/sessions` so uploads survive redeploys on the volume |

### Frontend (`web/`)

```bash
cd web
npm install
cp .env.example .env        # set VITE_CLERK_PUBLISHABLE_KEY
npm run dev                 # vite dev server, proxies /api → localhost:8000
npm run build               # → web/dist (what FastAPI serves)
```

Tabs are real routes, each hitting a live `/api/*` endpoint: **Calendar**
(`/api/calendar`), **Discover** (`/api/hackathons`), **People** (`/api/people`),
**Connect** (`/api/sessions/*` upload + `/sync`), **Settings** (`/api/me`).
Detail dialogs use `/api/hackathons/{id}` with teammate CRUD and
`/api/scrape-team/{id}` auto-find. PWA via `vite-plugin-pwa` (manifest icons
live in `web/public/`).

### Clerk setup (one-time)

1. Create a Clerk app (free tier). **Sign-in identifiers: email; enable the
   allowlist and add your Gmail.**
2. Copy the publishable key to `web/.env` (`VITE_CLERK_PUBLISHABLE_KEY`) and
   both backend keys into root `.env`.
3. In Clerk → **Session tokens**, default lifetime is fine (5 min rotation).

### Sync your registrations (PC → cloud)

```bash
uv run python scripts/capture_session.py --source unstop   # log in in the headed browser
# then: Connect tab → upload sessions/unstop.json → Sync
# or headless: curl -X POST -H "Authorization: Bearer $UPLOAD_TOKEN" -F file=@sessions/unstop.json http://<host>/api/sessions/unstop
```

The cloud replays the session headless, marks `is_registered` on matching
hackathons, and the calendar/reminders reflect it. Sessions expire — re-capture
as needed.

### Design

Dual-theme system (dark = Linear, light = Cal.com) is documented in
[`web/DESIGN.md`](web/DESIGN.md). Motion lives in `web/src/motion/config.ts`.