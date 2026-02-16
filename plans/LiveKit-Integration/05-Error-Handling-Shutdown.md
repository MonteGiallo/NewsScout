# Step 05: Error Handling and Graceful Shutdown

## Goal
Make voice adapter production-resilient. Handle failures in STT, LLM, TTS, and LiveKit connection. Add graceful shutdown matching the Telegram bot pattern.

## Previous Context
Depends on: 04-Voice-Pipeline-Filler
Reference: `interfaces/telegram/bot.py` for shutdown pattern

## Files
- `interfaces/voice/worker.py` (modify: shutdown handlers, error recovery)
- `interfaces/voice/plugins.py` (modify: error handling on plugin initialization)
- `shared/health_server.py` (modify: optional voice adapter health check)

## Pre-Verification
```bash
cd ~/projects/newsscout
uv run pytest -k "not real_api" --tb=short
# Expected: all pass
```

## Implementation

### 1. Graceful shutdown in worker.py
Follow `bot.py` pattern:
- Register signal handlers for SIGINT, SIGTERM
- Shutdown sequence:
  1. Stop accepting new room connections
  2. Disconnect from active LiveKit room(s)
  3. Close agent session
  4. Cancel pending async tasks
  5. Log shutdown complete
- Use `asyncio.Event` for shutdown coordination (same as bot.py)

### 2. Error handling — STT failures
- Deepgram STT can fail: network timeout, API key exhausted, audio format issues
- Wrap STT processing in try/except
- On failure: log error, send voice message "I didn't catch that, could you repeat?" via TTS
- Do NOT crash the agent — continue listening

### 3. Error handling — LLM failures
- Claude API can fail: rate limit (429), server error (500), timeout
- On failure: log error, send "I'm having trouble thinking right now, try again in a moment"
- Implement simple retry with backoff for 429s (max 2 retries)

### 4. Error handling — TTS failures
- Deepgram TTS can fail: same network/API issues
- On failure: log error — user won't hear anything but agent should not crash
- Next user input triggers normal flow again

### 5. Error handling — LiveKit connection
- Cloud connection can drop: network issues, token expiry
- LiveKit agents SDK has reconnection built in — verify it works
- Log disconnection and reconnection events

### 6. Health server integration (stretch goal)
- Add optional voice status to health check
- Only report voice health when voice adapter is running
- In `HealthServer.__init__`, accept optional `voice_agent` parameter
- Check: agent connected to LiveKit room

## Validation
```bash
uv run pytest -k "not real_api" --tb=short
# Expected: all tests pass
```
- Manual tests:
  1. Start voice agent, Ctrl+C → should shutdown cleanly with log messages
  2. Start voice agent without DEEPGRAM_API_KEY → should fail fast with clear error
  3. During conversation, if network blips → agent should recover

## Clean State
```bash
git add -A && git commit -m "feat(voice): error handling and graceful shutdown"
```

## Notes
- Don't over-engineer retries — simple is better for MVP
- The health server integration is a stretch goal — skip if complex
- Step 06 tests these error paths

## Post-Implementation Updates
[Agent fills after completing step]