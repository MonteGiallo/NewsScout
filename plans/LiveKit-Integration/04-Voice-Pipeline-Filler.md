# Step 04: Voice Pipeline with Filler

## Goal
Make the voice experience usable by injecting filler audio ("Sto cercando...", "Un momento...") while Claude processes tool calls. Without this, users hear 3-5 seconds of silence during news searches.

## Previous Context
Depends on: 03-LiveKit-Cloud-Setup (working connection to LiveKit Cloud)

## Files
- `interfaces/voice/worker.py` (modify: add filler injection logic)
- `interfaces/voice/prompts.py` (modify: add voice-specific system prompt adjustments)
- `interfaces/voice/filler.py` (create: filler management)

## Pre-Verification
```bash
cd ~/projects/newsscout
uv run pytest -k "not real_api" --tb=short
# Expected: all pass
# Manual: voice agent connects to LiveKit Cloud (from Step 03)
```

## Implementation

### 1. Create filler.py
- Define filler phrases (Italian + English based on VOICE_LANGUAGE setting)
- Italian: "Cerco le ultime notizie...", "Un momento...", "Sto analizzando...", "Fammi controllare..."
- English: "Let me search for that...", "One moment...", "Checking the latest news..."
- Random selection to avoid repetition
- Function signature: `get_filler(language: str = "en") -> str`

### 2. Modify worker.py — intercept tool calls
- The dual-agent pattern: Sonnet decides to call `search_news` tool → calls NewsAgent (Haiku) → returns summary
- Hook into the `before_llm_cb` or equivalent LiveKit agents callback
- When a function/tool call is detected in the LLM response stream:
  1. Immediately send a filler phrase to TTS
  2. Let the tool call execute in background
  3. When result returns, stream the actual response

### 3. LiveKit agents SDK approach
- `VoicePipelineAgent` supports `on("agent_started_speaking")`, `on("agent_stopped_speaking")` events
- Check livekit-agents docs for `FunctionCallInfo` or tool-call interception points
- Read current livekit-agents version: `uv run python -c "import livekit.agents; print(livekit.agents.__version__)"`
- Implementation depends heavily on SDK version — explore API before coding

### 4. Update prompts.py for voice optimization
- Voice responses should be shorter than text responses
- Add instruction to system prompt: responses must be concise, conversational, under 3 sentences for quick queries
- Avoid markdown, bullet points, URLs in voice responses (TTS reads them literally)

### 5. Barge-in verification
- LiveKit agents handle barge-in (user interrupts) natively via VAD (Silero)
- Verify: if user speaks while filler is playing, filler stops and new input is processed
- If not working, check VAD sensitivity settings in plugins.py

## Validation
```bash
uv run pytest -k "not real_api" --tb=short
# Expected: all tests pass
```
- Manual test via LiveKit Playground:
  1. Ask "What's the latest AI news?" → should hear filler, then response
  2. Interrupt during filler → should stop and process new input
  3. Ask simple question "How are you?" → should respond directly (no filler needed)
- Measure latency: time from end-of-speech to first audio response

## Clean State
```bash
git add -A && git commit -m "feat(voice): filler injection during tool calls, voice-optimized prompts"
```

## Notes
- Filler is the single biggest UX improvement for voice — prioritize getting this right
- If SDK doesn't support clean tool-call interception, fallback: time-based filler (if no response after 1.5s, inject filler)
- The dual-agent latency issue (Sonnet → Haiku → Sonnet) remains — filler masks it, doesn't fix it
- Step 05 adds error handling around all these new paths

## Post-Implementation Updates
[Agent fills after completing step]