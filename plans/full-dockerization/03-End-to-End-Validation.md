# 03 — End-to-End Validation

## Goal

Confirm the full system works as a unit: both containers running, Telegram bot responding to messages, LiveKit worker reachable from a client. This step produces no code changes — it is a structured validation and documentation of the final state.

## Scope

- In scope: smoke tests, log inspection, documenting startup commands in CLAUDE.md.
- Out of scope: new features, prompt changes, new news sources.

## Previous Context

- Depends on: `01-Dockerfile-Voice`, `02-Compose-Update`.
- Assumes: `.env` complete, Docker daemon running, LiveKit Cloud project active.

## Files

- `~/projects/newsscout/CLAUDE.md` (modify: add Operations section with compose commands)

## Pre-Verification
```bash
docker compose down -v  # clean slate, remove volumes
docker compose up --build -d
sleep 10
docker compose ps
```
Expect: both services `Up`, no `Restarting`.

## Implementation

Run the full validation sequence below. If any check fails, fix before proceeding. Document final state in CLAUDE.md under a new `## Operations` section.

CLAUDE.md Operations section must include:
- Start: `docker compose up -d`
- Stop: `docker compose down`
- Rebuild after code change: `docker compose up --build -d`
- Logs: `docker compose logs -f <service>`
- Full reset: `docker compose down -v && docker compose up --build -d`

## Validation

**Container health:**
```bash
docker compose ps
# Expect: newsscout-bot Up, newsscout-voice Up, no Restarting
```

**Telegram bot:**
```bash
docker compose logs newsscout --tail=30
# Expect: "Bot started" or equivalent startup log, no exceptions
# Manual: send a message to the bot on Telegram, verify response
```

**Voice worker:**
```bash
docker compose logs newsscout-voice --tail=30
# Expect: LiveKit connection established or worker waiting for dispatch
# No: ImportError, missing env var errors, repeated crash/restart
```

**Persistence check:**
```bash
docker compose down
docker compose up -d
# Send Telegram message, verify DB state persisted (bot remembers context if applicable)
```

**Restart resilience:**
```bash
docker compose restart newsscout-voice
docker compose ps  # back to Up within 15s
```

## Clean State
```bash
git add CLAUDE.md
git commit -m "docs: add operations section to CLAUDE.md, milestone complete"
git push origin feat/full-dockerization
```

Open PR to main. Squash merge after review.

## Notes

- If voice worker shows `waiting for room assignment` in logs — this is correct. The worker is connected to LiveKit Cloud and waiting for an incoming room. It is not a failure state.
- Volume persistence: `newsscout-data` survives `docker compose down` but is wiped by `docker compose down -v`. Never use `-v` in production.
- After merge, the one-liner to show the project to anyone: `git clone <repo> && cp .env.example .env && docker compose up -d`.

## Post-Implementation Updates

[Leave empty. Fill after completing the step.]