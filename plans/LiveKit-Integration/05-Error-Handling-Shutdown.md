# Step 05: Error Handling and Graceful Shutdown

## Goal
Make voice adapter production-resilient. Focus error handling where WE control the code: the tool function, filler injection, and session entrypoint. Respect that LiveKit agents SDK manages its own lifecycle (shutdown, reconnection, STT/TTS pipeline errors).

## Previous Context
Depends on: 04-Voice-Pipeline-Filler (filler injection working, ctx.session.say() without await)
Reference: `interfaces/telegram/bot.py` for patterns (but don't copy blindly — voice worker lifecycle is managed by `cli.run_app()`)

## Files
- `interfaces/voice/worker.py` (modify: error handling in tool function, entrypoint, and filler)
- `interfaces/voice/plugins.py` (modify: defensive plugin initialization)

## Pre-Verification
```bash
cd ~/projects/newsscout
uv run pytest -k "not real_api" --tb=short
# Expected: all pass
```

## Implementation

### 1. Understand what the SDK already handles
Before writing code, explore what LiveKit agents SDK handles automatically:
```bash
uv run python -c "from livekit.agents import AgentSession; help(AgentSession)"
uv run python -c "from livekit.agents import cli; help(cli.run_app)"
```

`cli.run_app()` already manages:
- Signal handling (SIGINT/SIGTERM)
- Worker registration and deregistration
- Process spawning and cleanup
- Reconnection to LiveKit Cloud

Do NOT re-implement shutdown signal handlers — they will conflict with the SDK.

### 2. Harden the tool function (search_and_analyze_news)
This is where OUR code can fail. Current error handling exists but needs improvement:

a) Filler injection failure — if `ctx.session.say()` fails, the search should still execute:
```python
try:
    ctx.session.say(filler, allow_interruptions=True)
except Exception as e:
    logger.warning("Filler injection failed", extra={"error": str(e)})
    # Continue — filler is nice-to-have, not critical
```

b) Search timeout — `asyncio.to_thread` can hang if NewsAgent/API is unresponsive:
- Wrap with `asyncio.wait_for(..., timeout=15.0)` — 15 seconds max
- On timeout: return user-friendly message "The search is taking too long, please try again"

c) Malformed results — strengthen the result validation:
- Check for None, empty dict, missing "summary" key
- Return clear fallback message instead of raw error

d) Generic exception — current catch-all exists, ensure it logs full traceback and returns a spoken-friendly message (no stack traces in voice)

### 3. Harden the entrypoint function
The `entrypoint()` async function can fail during setup:

a) Wrap `assistant.start()` and `ctx.connect()` in try/except:
- If connection fails, log error and return (don't leave zombie session)
- If `assistant.say()` greeting fails, log warning but continue (greeting is not critical)

b) The `await main_task` at the end can raise if the session errors out:
- Wrap in try/except, log the error
- Session cleanup happens automatically via SDK

### 4. Defensive plugin initialization in plugins.py
Plugin creation can fail if API keys are invalid or services unreachable:

a) `get_stt()`, `get_llm()`, `get_tts()` — wrap each in try/except:
- Log which plugin failed and with what error
- Re-raise with clear message: "Failed to initialize Deepgram STT: {error}"
- This surfaces config issues at startup, not mid-conversation

b) `get_vad()` — Silero VAD loads a model file. If it fails:
- Log error with clear message
- Re-raise (VAD is required, no fallback possible)

### 5. Verify SDK shutdown behavior
Manual test — do NOT implement custom shutdown:
- Start worker: `uv run python -m interfaces.voice.worker start`
- Connect via Playground, start a conversation
- Hit Ctrl+C in terminal
- Verify: worker logs shutdown, disconnects cleanly, exits with code 0
- If it doesn't exit cleanly, THEN investigate — but expect the SDK handles it

## Validation
```bash
uv run pytest -k "not real_api" --tb=short
# Expected: all tests pass
```

Manual tests:
1. Start worker, Ctrl+C → verify clean shutdown (SDK handles it)
2. Remove DEEPGRAM_API_KEY from .env, start worker → should fail fast with clear error from validate_adapter_config (Step 02)
3. Ask for news search → should hear filler, then response (filler failure doesn't break search)
4. Ask for news twice quickly → second search should work even if first is slow

## Clean State
```bash
git add -A && git commit -m "feat(voice): error handling for tool calls, entrypoint, and plugins"
```

## Notes
- Key principle: harden YOUR code, trust the SDK for its responsibilities
- Don't add retry logic for LLM calls — the Anthropic SDK already has retry built in
- Don't add reconnection logic — LiveKit SDK handles it
- The health server integration is dropped from this step — voice worker runs as a separate process, integrating with the Telegram bot's health server adds coupling without clear benefit for MVP
- Step 06 tests these error paths

## Post-Implementation Updates

### What was implemented
- **`interfaces/voice/worker.py`**: 4 hardening points:
  1. Filler injection wrapped in separate try/except (non-blocking failure)
  2. `asyncio.to_thread()` wrapped with `asyncio.wait_for(timeout=15.0)` — returns voice-friendly message on timeout
  3. `asyncio.TimeoutError` caught separately before generic Exception to give specific user message
  4. Entrypoint stratified: init block, connect block, greeting block, main_task block — each with appropriate error handling
  5. `import traceback` moved to top-level (was previously inline inside function)
  6. Error messages returned to voice are now user-friendly, not technical (raw `str(e)` removed from user-facing messages)
  7. Result validation strengthened: added `isinstance(result, dict)` check alongside existing None/summary checks

- **`interfaces/voice/plugins.py`**: Added `import logging` + try/except to all 4 factory functions (get_stt, get_llm, get_tts, get_vad). Each re-raises as `RuntimeError(f"Failed to initialize X: {e}")` — surfaces config issues at startup with clear messages.

### What was NOT implemented (intentionally)
- No custom SIGINT/SIGTERM handlers — `cli.run_app()` handles this
- No reconnection logic — LiveKit SDK handles it
- No LLM retry logic — Anthropic SDK has built-in retry
- No health server integration — out of scope for MVP (would add coupling)

### Test outcome
- 46 tests pass (no regressions). Existing `test_worker_startup_sequence` test passes unchanged — the new try/except wrappers are transparent in the happy path.

### Pattern confirmed
The `entrypoint()` initialization try block covers `get_vad()`, `Agent()`, `AgentSession()` together. If any fails, `assistant` is never assigned and we return early cleanly. Python's lack of block scoping means variables assigned inside try{} are accessible after — no need for pre-assignment to None.

### Next step
06-Test-Coverage is ready. The new error paths (timeout, filler failure, plugin init failure, connect failure) need unit tests that verify correct log messages and return values.