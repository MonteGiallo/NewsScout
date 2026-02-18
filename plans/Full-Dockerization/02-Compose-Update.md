# 02 — Compose Update

## Goal

Add the `newsscout-voice` service to `docker-compose.yml` so both adapters start with a single `docker compose up`. Depends on Dockerfile.voice from step 01.

## Scope

- In scope: modify `docker-compose.yml` to add second service.
- Out of scope: any changes to Dockerfiles, Python code, or .env structure.

## Previous Context

- Depends on: `01-Dockerfile-Voice`.
- Assumes: `Dockerfile.voice` builds successfully. Shared volume `newsscout-data` already defined in compose.

## Files

- `~/projects/newsscout/docker-compose.yml` (modify: add newsscout-voice service)

## Pre-Verification
```bash
pwd && git status
docker compose config  # current compose validates without errors
docker compose up -d newsscout  # existing service starts clean
docker compose down
```

## Implementation

Add `newsscout-voice` service under `services:` with:
- `build.context: .` and `build.dockerfile: Dockerfile.voice`
- `container_name: newsscout-voice`
- `restart: unless-stopped`
- `env_file: .env`
- `environment`: same DB_PATH, LOG_FILE, BACKUP_DIR as the telegram service
- `volumes`: mount same `newsscout-data:/data`
- No `ports` (voice worker does not expose HTTP)
- No `healthcheck` (intentional, documented in 00)
- `depends_on: newsscout` is NOT needed — the two adapters are independent

Final docker-compose.yml structure:
```yaml
services:
  newsscout:
    build: .
    container_name: newsscout-bot
    restart: unless-stopped
    env_file: .env
    environment:
      - DB_PATH=/data/newsscout.db
      - LOG_FILE=/data/logs/newsscout.log
      - BACKUP_DIR=/data/backups
    volumes:
      - newsscout-data:/data
    ports:
      - "8080:8080"

  newsscout-voice:
    build:
      context: .
      dockerfile: Dockerfile.voice
    container_name: newsscout-voice
    restart: unless-stopped
    env_file: .env
    environment:
      - DB_PATH=/data/newsscout.db
      - LOG_FILE=/data/logs/newsscout.log
      - BACKUP_DIR=/data/backups
    volumes:
      - newsscout-data:/data

volumes:
  newsscout-data:
```

## Validation
```bash
docker compose config  # must parse without errors, shows both services
docker compose up --build -d
docker compose ps  # both containers show "running" or "Up"
docker compose logs newsscout --tail=20  # bot started, no crash
docker compose logs newsscout-voice --tail=20  # worker connected to LiveKit or waiting for room
docker compose down
```

Expect: no `Restarting` state on either container within 60 seconds of startup.

## Clean State
```bash
git add docker-compose.yml
git commit -m "feat: add newsscout-voice service to docker-compose"
```

## Notes

- SQLite concurrent access: both services mount the same volume. The Telegram bot writes to SQLite; the voice adapter reads user context. aiosqlite handles this with WAL mode — verify WAL is enabled in memory/user_store.py if concurrent write issues appear.
- If the voice worker exits immediately, check logs for missing env vars (`LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`).
- `restart: unless-stopped` means a crash loop will keep retrying — check logs early.

## Post-Implementation Updates

Completed 2026-02-18.

**Pre-approved action applied first**: removed `curl` apt-get install block from `Dockerfile.voice` (lines 6-7 of the original file). The block was a leftover from a HEALTHCHECK that was intentionally omitted — curl was unused and added unnecessary image weight.

**Implementation**: added `newsscout-voice` service to `docker-compose.yml` exactly as specified. No deviations from the plan.

**Validation results**:
- `docker compose config --services` → `newsscout` + `newsscout-voice` (both parsed correctly)
- `docker compose up --build -d` → both images built, both containers started
- `docker compose ps` → `newsscout-bot`: Up (health: starting); `newsscout-voice`: Up — no Restarting state
- `docker compose logs newsscout --tail=20` → bot polling active, processed a live Telegram message during test
- `docker compose logs newsscout-voice --tail=20` → LiveKit worker started, preloaded plugins, HTTP internal server on :8081 (internal livekit-agents health port, not exposed), waiting for rooms
- `docker compose down` → clean teardown, no errors

**Observation**: the voice worker exposes an internal HTTP server on port 8081 (livekit-agents internal health endpoint). This is NOT exposed in compose and requires no action — consistent with global rule "no healthcheck for voice service".