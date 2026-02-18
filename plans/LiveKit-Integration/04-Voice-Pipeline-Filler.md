# Step 04: Voice Pipeline with Filler

## Goal
Make the voice experience usable by injecting filler audio while Claude processes tool calls. Currently ~7.5s silence during news searches. Filler masks the latency of the dual-agent pattern (Sonnet → Haiku → Sonnet).

## Previous Context
Depends on: 03-LiveKit-Cloud-Setup (working end-to-end voice pipeline verified via LiveKit Playground)
Architecture: worker.py uses `AgentSession` + `@function_tool` decorator, NOT `VoicePipelineAgent`

## Files
- `interfaces/voice/worker.py` (modify: add filler injection in tool function, optimize system prompt)
- `interfaces/voice/filler.py` (create: filler phrase management)

## Pre-Verification
```bash
cd ~/projects/newsscout
uv run pytest -k "not real_api" --tb=short
# Expected: all pass
```

## Implementation

### 1. Create interfaces/voice/filler.py
- Define filler phrases in English and Italian
- English: "Let me search for that...", "One moment...", "Checking the latest news...", "Looking into it..."
- Italian: "Cerco le ultime notizie...", "Un momento...", "Sto analizzando...", "Fammi controllare..."
- Random selection to avoid repetition (don't repeat last used phrase)
- Function signature: `get_filler(language: str = "en") -> str`
- Use `random.choice` with simple last-used tracking

### 2. Add filler injection in search_and_analyze_news tool
The `@function_tool` function `search_and_analyze_news` in worker.py has access to `ctx: RunContext`.
`ctx.session` gives access to the `AgentSession` which has the `say()` method.

Strategy — inject filler INSIDE the tool function, before the slow operation:
```python
@function_tool
async def search_and_analyze_news(ctx: RunContext, query: str, max_results: int = 5) -> str:
    filler = get_filler("en")
    await ctx.session.say(filler, allow_interruptions=True)
    # ... existing search logic continues
```

This is the simplest approach: no SDK event hooks needed, no callback interception. The filler plays while `asyncio.to_thread(news_agent_brain.fetch_news, ...)` executes.

IMPORTANT: Explore `RunContext` and `AgentSession` API before coding to verify `ctx.session.say()` works from inside a tool function. Run:
```bash
uv run python -c "from livekit.agents import RunContext; help(RunContext)"
```

If `ctx.session` is not available, fallback: store the `AgentSession` instance (`assistant` variable in `entrypoint`) as a module-level reference that the tool function can access.

### 3. Optimize system prompt in worker.py
The SYSTEM_PROMPT is inline in worker.py (prompts.py does not exist — confirmed in Step 01).
Update it for better voice UX:
- Keep responses under 2-3 sentences for quick queries
- Never read URLs, file paths, or markdown formatting aloud
- Use natural spoken transitions ("Here's what I found..." not "Results:")
- When summarizing news, lead with the most important point
- Don't enumerate items ("first, second, third") — conversational flow instead

### 4. Barge-in verification
- LiveKit agents handle barge-in natively via Silero VAD (already configured in plugins.py)
- Verify: if user speaks while filler is playing, filler stops and new input is processed
- If barge-in doesn't work during `say()`, try `allow_interruptions=True` parameter
- If still not working, check VAD sensitivity in `get_vad()` in plugins.py

## Validation
```bash
uv run pytest -k "not real_api" --tb=short
# Expected: all tests pass
```
Manual tests via LiveKit Playground (`uv run python -m interfaces.voice.worker start`):
1. "Search for the latest news about electric vehicles" → should hear filler phrase, then response
2. Interrupt during filler by speaking → should stop filler and process new input
3. "How are you?" → should respond directly with no filler (no tool call triggered)
4. Two consecutive news searches → should hear DIFFERENT filler phrases

## Clean State
```bash
git add -A && git commit -m "feat(voice): filler injection during tool calls, voice-optimized prompts"
```

## Notes
- The approach of injecting filler inside the tool function is simpler and more reliable than SDK event hooks
- If `ctx.session.say()` doesn't work from inside the tool, the fallback (module-level session reference) is equally valid — just less clean
- Filler masks latency, doesn't reduce it. The dual-agent round trip remains ~7.5s
- Step 05 adds error handling around the filler and tool call paths

## Post-Implementation Updates

### API findings (verified against livekit-agents 1.4.1)
- `RunContext.session` is a readonly property — `ctx.session` works inside `@function_tool`
- `AgentSession.say()` is **not** a coroutine (`iscoroutinefunction` → False). Returns `SpeechHandle`.
- `SpeechHandle` implements `__await__` — awaitable if you want to block until playout. For filler we do NOT await it, so it plays concurrently with `asyncio.to_thread`.
- `allow_interruptions=True` on `say()` enables barge-in natively (Silero VAD already handles detection).

### Implementation decisions
- Filler called **without `await`** — fire-and-forget so news search starts immediately in parallel.
- Module-level `_last_filler: dict[str, str]` per-language tracking avoids consecutive repetitions.
- 4 English phrases + 4 Italian phrases provide enough variety for typical sessions.
- `SYSTEM_PROMPT` updated with 7 explicit voice-UX rules (no markdown, spoken transitions, importance-first structure).

### Files changed
- `interfaces/voice/filler.py` — created (new)
- `interfaces/voice/worker.py` — import added, filler injection in tool, system prompt updated