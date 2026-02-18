# Full Dockerization — General View

## Feature Overview

Building a complete Docker Compose setup that runs both adapters (Telegram bot + LiveKit voice worker) as isolated services. Objective: `docker compose up --build` starts the full application with zero local dependencies beyond Docker and a valid `.env`.

End state: two containers running, Telegram bot responding, LiveKit worker connected to LiveKit Cloud, both manageable via standard compose commands.

## Canonical Artifacts

- Master plan: `~/projects/newsscout/plans/Full-Dockerization/00-General-View.md`
- Step files: `~/projects/newsscout/plans/Full-Dockerization/NN-*.md`

## Step Sequence

- `01-Dockerfile-Voice` → create Dockerfile.voice for the voice adapter
- `02-Compose-Update` → add newsscout-voice service to docker-compose.yml
- `03-End-to-End-Validation` → full compose up, log verification, manual smoke test

Hard dependencies: 02 depends on 01. 03 depends on 02.

Manual change policy: steps are not renumbered or reordered by the coding agent. Propose changes explicitly in Post-Implementation Updates.

## Global Rules — USE

- Package manager: `uv` only. Never pip.
- Both Dockerfiles share the same base image and layer structure as the existing `Dockerfile`.
- ENV vars come exclusively from `.env` via `env_file` in compose — never hardcoded.
- Volume `newsscout-data` is shared between services (SQLite DB, logs, backups live there).
- CMD uses `uv run python -m <module> <subcommand>` pattern.
- LiveKit voice worker production subcommand: `start` (not `dev`).

## Global Rules — AVOID

- Do not add a healthcheck HTTP endpoint to the voice worker — it does not expose HTTP. Omit healthcheck for that service.
- Do not modify `agent/core.py` — immutable, shared between adapters.
- Do not change `shared/config.py` logic unless a config gap is discovered (flag first).
- Do not introduce new Python dependencies for this milestone.

## Dependencies

No new Python dependencies. Docker and Docker Compose (v2, plugin syntax `docker compose`) required on host.

## Project Context

- Existing Dockerfile: `~/projects/newsscout/Dockerfile` (Telegram bot, CMD `interfaces.telegram.bot`)
- Existing compose: `~/projects/newsscout/docker-compose.yml` (single service `newsscout`)
- Voice entrypoint: `~/projects/newsscout/interfaces/voice/worker.py`
- Config: `~/projects/newsscout/shared/config.py`
- Agent logs: `~/projects/newsscout/CLAUDE.md`, `~/projects/newsscout/GEMINI.md`
- `.env` contains: `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, Anthropic, Deepgram, Telegram keys.

## Testing

- Per-step: see each step's Validation section.
- Integration: `docker compose up --build` → both containers reach running state → no crash loops.
- End-to-end: send Telegram message → bot responds. Connect LiveKit client to room → worker responds.

## Rollback / Clean State

- Branch: `feat/full-dockerization` created before step 01.
- Commit per step after validation passes.
- Revert: `git revert HEAD` or `git reset --hard <last-green-sha>`.
- Compose teardown: `docker compose down -v` to reset volumes if needed.

## Plan Maintenance Rules

- Update `00` when: new env var requirements discovered, base image changes, compose version constraints found.
- Propose manually (do not auto-change): new steps, reordering, scope expansion beyond dockerization.
- Conflict handling: if instructions conflict with existing CLAUDE.md or codebase reality, stop and record in Open Questions.

## Open Questions / Conflicts

- None at plan creation time.