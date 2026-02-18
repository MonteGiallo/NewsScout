# 01 — Dockerfile.voice

## Goal

Create `Dockerfile.voice` for the LiveKit voice adapter. This is a minimal variation of the existing `Dockerfile` with a different CMD. Must be done before compose can reference it.

## Scope

- In scope: create `Dockerfile.voice` at repo root.
- Out of scope: docker-compose.yml changes (step 02), any code changes in interfaces/voice/.

## Previous Context

- Depends on: none (first step).
- Assumes: existing `Dockerfile` is valid and builds successfully. `.env` contains all required LiveKit keys.

## Files

- `~/projects/newsscout/Dockerfile.voice` (create)

## Pre-Verification
```bash
pwd  # must be ~/projects/newsscout
git status  # clean working tree on feat/full-dockerization branch
docker build -t newsscout-test .  # existing Dockerfile builds without errors
```

## Implementation

- Copy the full content of `Dockerfile` to `Dockerfile.voice`.
- Change only the final CMD line:
  - From: `CMD ["uv", "run", "python", "-m", "interfaces.telegram.bot"]`
  - To: `CMD ["uv", "run", "python", "-m", "interfaces.voice.worker", "start"]`
- Remove the HEALTHCHECK block entirely — voice worker does not expose HTTP.
- Keep EXPOSE 8080 removal as well (voice worker has no HTTP port).
- All other layers (uv install, COPY structure, /data dirs) remain identical.

## Code Snippet

Final lines of Dockerfile.voice:
```dockerfile
RUN mkdir -p /data/backups /data/logs

CMD ["uv", "run", "python", "-m", "interfaces.voice.worker", "start"]
```

## Validation
```bash
docker build -f Dockerfile.voice -t newsscout-voice-test .
```
Expect: build completes without errors, same layer count as main Dockerfile minus healthcheck.
```bash
docker run --rm --env-file .env newsscout-voice-test python -c "from interfaces.voice.worker import *; print('import ok')"
```
Expect: no ImportError.

## Clean State
```bash
git add Dockerfile.voice
git commit -m "feat: add Dockerfile.voice for LiveKit voice adapter"
```

## Notes

- The `start` subcommand connects to LiveKit Cloud using `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` from env. Without a room dispatch configured on LiveKit Cloud, the worker will start and wait — this is expected behavior, not a crash.
- Next step uses this file as `dockerfile: Dockerfile.voice` in compose.

## Post-Implementation Updates

**Completed: 2026-02-18**

### What was done
- Created `Dockerfile.voice` at repo root.
- Removed `EXPOSE 8080` and `HEALTHCHECK` block from the Telegram Dockerfile copy.
- Changed `CMD` to `["uv", "run", "python", "-m", "interfaces.voice.worker", "start"]`.
- All other layers (base image, curl, uv install, COPY structure, /data dirs) kept identical.

### Validation outcome: PASS
- `docker build -f Dockerfile.voice -t newsscout-voice-test .` → success, all 14 layers cached (shared with main Dockerfile).
- Smoke test: `docker run --rm ... newsscout-voice-test uv run python -c "from interfaces.voice.worker import *; print('import ok')"` → `import ok`.

### Validation command correction
The plan's smoke test used `python -c` (system Python) instead of `uv run python -c`.
Because `uv` installs packages into a `.venv`, the system Python cannot find `livekit`.
**Corrected command** (also applied to step 03 validation):
```bash
docker run --rm --env-file .env newsscout-voice-test \
  uv run python -c "from interfaces.voice.worker import *; print('import ok')"
```

### Observation (non-blocking)
On first `uv run`, the local `newsscout` package is rebuilt inside the container (~500ms). This is identical behaviour to the Telegram bot container and is not specific to Dockerfile.voice. No action required for this step.