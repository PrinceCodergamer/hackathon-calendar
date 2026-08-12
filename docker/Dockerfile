# Hackathon Calendar — one container: FastAPI (web dashboard) + scheduler + Telegram bot.
#
# Stage 1: build the React PWA → web/dist
# Stage 2: Python runtime with Playwright Chromium (headless session-sync + teammate
#          scrape). SQLite lives on a mounted volume at /data so it survives redeploys.
#
#   docker build -t hackathon-calendar -f docker/Dockerfile .
#   docker run -p 8000:8000 -v hackcal-data:/data --env-file .env hackathon-calendar

# ---------- stage 1: frontend ----------
FROM node:22-alpine AS web-build
WORKDIR /app/web
# Vite bakes VITE_CLERK_PUBLISHABLE_KEY into the bundle at build time (the Clerk
# React SDK reads it from import.meta.env), so it MUST be passed here:
#   docker build -t hackathon-calendar -f docker/Dockerfile \
#     --build-arg VITE_CLERK_PUBLISHABLE_KEY=pk_live_...
ARG VITE_CLERK_PUBLISHABLE_KEY=
ENV VITE_CLERK_PUBLISHABLE_KEY=$VITE_CLERK_PUBLISHABLE_KEY
COPY web/package.json web/package-lock.json* ./
RUN npm ci --no-audit --no-fund || npm install --no-audit --no-fund
COPY web/ ./
RUN npm run build   # → /app/web/dist (StaticFiles mount in web/app.py)

# ---------- stage 2: python runtime ----------
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# Playwright Chromium system deps (pin the known-good set for Debian bookworm)
RUN apt-get update && apt-get install -y --no-install-recommends \
      libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 \
      libdrm2 libdbus-1-3 libxkbcommon0 libatspi2.0-0 libxcomposite1 \
      libxdamage1 libxfixes3 libxrandr2 libgbm1 libxcb1 libasound2 \
      fonts-liberation ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first (layer-cached); editable-free install of the package.
COPY pyproject.toml ./
COPY src/ ./src/
RUN pip install . \
    && python -m playwright install chromium --with-deps \
    && python -m playwright install-deps chromium || true

# Copy the built frontend from stage 1
COPY --from=web-build /app/web/dist ./web/dist

# Runtime data (SQLite + captured sessions) — mount a volume here.
VOLUME ["/data"]
ENV DATABASE_PATH=/data/hackathon_calendar.db \
    SESSIONS_DIR=/data/sessions

EXPOSE 8000
CMD ["uvicorn", "hackathon_calendar.web.app:app", "--host", "0.0.0.0", "--port", "8000"]
