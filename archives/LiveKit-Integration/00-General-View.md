# LiveKit Voice Integration

## Feature Overview
- **What**: Production-ready voice interface for NewsScout using LiveKit Cloud. Users talk to the bot, it searches news and responds vocally.
- **Why**: Voice is the primary requested feature from VivaDrive.
- **End state**: Voice agent connects to LiveKit Cloud, processes speech via Deepgram STT, routes through Claude (dual-agent pattern with filler), responds via Deepgram TTS. Graceful shutdown, structured logging, error handling, test coverage.

## Step Sequence
- 00-General-View → master roadmap (this file)
- 01-Quick-Fixes → model alignment, logging, dead dependency removal
- 02-Config-Refactor → optional fields per adapter, per-adapter validation
- 03-LiveKit-Cloud-Setup → account, keys, connection verification
- 04-Voice-Pipeline-Filler → filler injection during tool calls, barge-in support
- 05-Error-Handling-Shutdown → graceful shutdown, failure recovery, health integration
- 06-Test-Coverage → unit + integration tests for voice pipeline

Dependencies: 01 → 02 → 03 → 04 → 05 → 06 (strictly sequential)

## Global Rules - USE
- `logging.getLogger(__name__)` for all logging (no print())
- `shared/config.py` as single config source
- `uv` for all package management
- Type hints on all function signatures
- Async/await everywhere (no sync blocking in voice pipeline)
- LiveKit agents SDK patterns: `AgentSession`, `VoicePipelineAgent`
- Models: `claude-haiku-4-5-20251001` (agent/tools), `claude-sonnet-4-5-20250929` (voice LLM)
- Deepgram for both STT and TTS (already configured)

## Global Rules - AVOID
- `pip install` — always `uv add` / `uv remove`
- `print()` — always `logger`
- Modifying `agent/core.py` — shared with all adapters, immutable
- Self-hosting LiveKit — use LiveKit Cloud
- `livekit-plugins-openai` — not used, remove in Step 01
- Sync calls in async context — blocks the event loop, kills voice latency

## Dependencies
Already in pyproject.toml:
- livekit-agents (installed, check version compat with Cloud)
- livekit-plugins-deepgram (STT + TTS)
- livekit-plugins-silero (VAD)
- livekit-plugins-anthropic (Claude LLM)

To remove:
- livekit-plugins-openai (unused)

No new dependencies expected.

## Project Context
- `CLAUDE.md` — source of truth, update after each step
- `GEMINI.md` — architecture decisions log
- `plans/LiveKit-Integration/00-General-View.md` — this file
- `plans/LiveKit-Integration/00-Current-State.md` — analysis report from pre-planning
- `interfaces/voice/` — existing code (worker.py, plugins.py, prompts.py)
- `agent/core.py` — shared agentic loop (DO NOT MODIFY)
- `shared/config.py` — centralized settings
- `shared/health_server.py` — health check infrastructure
- `interfaces/telegram/bot.py` — reference for shutdown/error patterns

## Testing
- Per-step: `uv run pytest -k "not real_api" --tb=short` (must pass after every step)
- Integration: voice pipeline mock test (Step 06)
- End-to-end: manual test with LiveKit Cloud (Step 03 onward)

## Rollback
- Branch: `git checkout -b feat/livekit-integration` before Step 01
- Commit per step: `git add -A && git commit -m "feat(voice): <step description>"`
- Squash-merge to main after Step 06 passes all tests