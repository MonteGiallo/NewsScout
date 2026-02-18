# Step 06: Test Coverage

## Goal
Add meaningful tests for the voice pipeline. Cover: filler selection, plugin defensive init, tool function error paths (timeout, filler failure, malformed results), entrypoint error handling. Current state: 1 test (startup only).

## Previous Context
Depends on: 05-Error-Handling-Shutdown (all voice code finalized with stratified error handling)

## Files
- `tests/interfaces/voice/test_worker.py` (modify: expand coverage for tool function and entrypoint)
- `tests/interfaces/voice/test_plugins.py` (create: plugin defensive initialization tests)
- `tests/interfaces/voice/test_filler.py` (create: filler module tests)

## Pre-Verification
```bash
cd ~/projects/newsscout
uv run pytest -k "not real_api" --tb=short
# Expected: all pass (46)
```

## Implementation

### 1. test_filler.py
- Test `get_filler("en")` returns string from English phrases
- Test `get_filler("it")` returns string from Italian phrases
- Test randomness: 10 calls don't all return same phrase (at least 2 distinct)
- Test unknown language falls back to English
- Test consecutive calls don't repeat last used phrase (last-used tracking)

### 2. test_plugins.py
Test the defensive init pattern from Step 05:
- Mock `deepgram.STT` successfully → `get_stt()` returns instance
- Mock `deepgram.STT` raising Exception → `get_stt()` raises `RuntimeError("Failed to initialize Deepgram STT: ...")`
- Same pattern for `get_llm()`, `get_tts()`, `get_vad()`
- Verify `get_llm()` passes correct model string (`claude-sonnet-4-5-20250929`)
- Mock at class level: `patch("interfaces.voice.plugins.deepgram.STT")`

### 3. test_worker.py — tool function error paths
The `search_and_analyze_news` function has 4 error paths from Step 05. Test each:

a) **Filler failure**: mock `ctx.session.say()` to raise → search should still execute and return results
b) **Search timeout**: mock `asyncio.to_thread` to hang → `asyncio.wait_for` should raise TimeoutError → function returns timeout message
c) **Malformed results**: mock `news_agent_brain.fetch_news` returning None / empty dict / dict without "summary" → function returns fallback message
d) **Generic exception**: mock `fetch_news` raising Exception → function returns error message, not stack trace

Mocking strategy for tool function:
- `search_and_analyze_news` is a `@function_tool` decorated function — test the inner logic
- Mock `ctx` as MagicMock with `ctx.session.say` as MagicMock
- Mock `news_agent_brain.fetch_news` at module level: `patch("interfaces.voice.worker.news_agent_brain")`
- For timeout test: `patch("interfaces.voice.worker.asyncio.wait_for", side_effect=asyncio.TimeoutError)`

### 4. test_worker.py — entrypoint error paths
- Mock `ctx.connect()` raising Exception → entrypoint logs error, doesn't crash
- Mock `assistant.start()` raising Exception → entrypoint logs error, doesn't crash
- Mock greeting `assistant.say()` raising Exception → session continues (greeting is non-critical)

Mocking strategy for entrypoint:
- Mock `AgentSession`, `Agent`, plugin functions
- The entrypoint is `async def entrypoint(ctx: JobContext)` — call it directly with mocked ctx

### 5. Mocking principles
- Test YOUR code behavior, not SDK internals
- Mock at boundaries: SDK classes, API calls, external services
- If a test requires mocking more than 3 levels deep, it's testing implementation not behavior — simplify or skip
- If a test is fragile due to SDK internals, mark with `@pytest.mark.xfail(reason="depends on SDK internals")` and document

## Validation
```bash
uv run pytest -k "not real_api" --tb=short -v
# Expected: all tests pass, voice tests visible in output

uv run pytest tests/interfaces/voice/ -v --tb=short
# Expected: all voice-specific tests pass, clear test names
```

## Clean State
```bash
git add -A && git commit -m "feat(voice): test coverage for voice pipeline"
```

## Final Milestone Close
```bash
uv run pytest -k "not real_api" --tb=short
# ALL tests pass
git log --oneline feat/livekit-integration ^main
# Review all commits
# When ready:
git checkout main
git merge --squash feat/livekit-integration
git commit -m "feat: LiveKit voice integration (Steps 01-06)"
git push
```

## Notes
- Prioritize: filler tests (easy, high value) → plugin init tests (medium) → tool error paths (most important) → entrypoint tests (complex mocking)
- The existing test in test_worker.py tests startup sequence — keep it, build around it
- Don't test SDK shutdown behavior — we verified manually in Step 05 that Ctrl+C works
- Update CLAUDE.md after merge with voice integration status

## Post-Implementation Updates

### Risultati (2026-02-18)
- Totale test: 70 (da 46 → +24 nuovi test voice)
- Nuovi file creati: `test_filler.py` (6 test), `test_plugins.py` (10 test)
- File espanso: `test_worker.py` (da 1 → 9 test)

### Pattern confermati
- `FunctionTool.__call__` chiama direttamente `self._func(...)` → i tool `@function_tool` si testano con `await search_and_analyze_news(ctx=mock, query=...)` senza unwrapping
- `patch("asyncio.wait_for", new_callable=AsyncMock, side_effect=asyncio.TimeoutError)` funziona per simulare timeout (Python 3.12 auto-usa AsyncMock per async functions)
- `patch("interfaces.voice.plugins.silero.VAD.load")` è la sintassi corretta per classmethod (non `silero.VAD`)
- `asyncio.create_task` + mocked `asyncio.sleep` funziona correttamente nei test async: lo sleep mockato cede comunque il controllo all'event loop, permettendo ai task di eseguire

### Warning noti (benign)
- `RuntimeWarning: coroutine '...' was never awaited` — quirk GC del framework mock con AsyncMock + asyncio tasks; presente anche prima dello step 06; non indica bug nel codice testato
- Il warning su `to_thread` appare solo nel test con `return_value = None` (GC timing issue con MagicMock)

### Struttura mock per entrypoint tests
- `mock_plugins` fixture (mocker) + `with patch(...)` per AgentSession/Agent sono compatibili (patch set disgiunti)
- Per test "plugin init failure" non usare `mock_plugins` — serve che il plugin factory fallisca
- `asyncio.sleep` va sempre mockato con `new_callable=AsyncMock` negli entrypoint test per evitare rallentamenti