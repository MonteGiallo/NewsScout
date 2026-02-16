# Step 03: LiveKit Cloud Setup

## Goal
Create LiveKit Cloud account, configure API keys, verify the voice worker connects and joins a room. No pipeline changes — just prove the infrastructure works.

## Previous Context
Depends on: 02-Config-Refactor (voice adapter must start without telegram keys)

## Files
- `.env` (modify: add real LiveKit Cloud + Deepgram keys)
- `.env.example` (modify: update LiveKit URL to wss:// cloud format)
- `interfaces/voice/worker.py` (modify: if connection logic needs cloud URL adjustment)

## Pre-Verification
```bash
cd ~/projects/newsscout
uv run pytest -k "not real_api" --tb=short
# Expected: all pass
```

## Implementation

### 1. Create LiveKit Cloud account
- Go to https://cloud.livekit.io/
- Create project
- Copy: API Key, API Secret, WebSocket URL (format: `wss://<project>.livekit.cloud`)

### 2. Create Deepgram account (if not already)
- Go to https://console.deepgram.com/
- Create API key with STT + TTS permissions
- Free tier: sufficient for development

### 3. Update .env
```
LIVEKIT_API_KEY=<real key>
LIVEKIT_API_SECRET=<real secret>
LIVEKIT_URL=wss://<project>.livekit.cloud
DEEPGRAM_API_KEY=<real key>
```

### 4. Update .env.example
- Change `LIVEKIT_URL=ws://localhost:7880` to `LIVEKIT_URL=wss://your-project.livekit.cloud`

### 5. Test connection
```bash
uv run python -m interfaces.voice.worker
```
- Expected: worker starts, connects to LiveKit Cloud, waits for participants
- Worker should log connection success (uses logging from Step 01)
- Ctrl+C to stop

### 6. Test with LiveKit Playground
- Go to https://cloud.livekit.io/ dashboard → Playground
- Create a room, join it
- The agent should auto-join and respond to voice
- This is the first real end-to-end voice test

## Validation
```bash
uv run pytest -k "not real_api" --tb=short
# Expected: all tests still pass (no code logic changed)
```
- Manual: agent connects to LiveKit Cloud without errors
- Manual: agent joins room when participant connects

## Clean State
```bash
git add -A && git commit -m "feat(voice): livekit cloud setup and connection verified"
```
- Do NOT commit .env (should be in .gitignore)
- DO commit .env.example changes

## Notes
- If `livekit-agents` version is old, may need `uv update livekit-agents`
- LiveKit Cloud free tier has limits — check dashboard for minutes/month
- The voice responses will work but be slow (no filler yet) — that's Step 04
- If connection fails, check: wss:// (not ws://), correct API key/secret, firewall allows outbound WebSocket

## Post-Implementation Updates
[Agent fills after completing step]