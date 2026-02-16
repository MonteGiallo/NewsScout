# Step 06: Test Coverage

## Goal
Add meaningful tests for the voice pipeline. Cover: plugin initialization, filler selection, error handling paths, shutdown sequence. Current state: 1 test (startup only).

## Previous Context
Depends on: 05-Error-Handling-Shutdown (all voice code finalized)

## Files
- `tests/interfaces/voice/test_worker.py` (modify: expand coverage)
- `tests/interfaces/voice/test_plugins.py` (create: plugin initialization tests)
- `tests/interfaces/voice/test_filler.py` (create: filler module tests)

## Pre-Verification
```bash
cd ~/projects/newsscout
uv run pytest -k "not real_api" --tb=short
# Expected: all pass
```

## Implementation

### 1. test_filler.py
- Test `get_filler("en")` returns string from English phrases
- Test `get_filler("it")` returns string from Italian phrases
- Test randomness: 10 calls don't all return same phrase
- Test unknown language falls back to English

### 2. test_plugins.py
- Test `get_stt()` returns Deepgram STT instance with correct config
- Test `get_llm()` returns Anthropic LLM with correct model string (`claude-sonnet-4-5-20250929`)
- Test `get_tts()` returns Deepgram TTS instance
- Test `get_vad()` returns Silero VAD instance
- Mock the actual SDK classes — don't make real API calls

### 3. test_worker.py (expand)
- Existing: startup sequence test
- Add: shutdown sequence test (signal handler triggers clean disconnect)
- Add: config validation test (missing LIVEKIT_API_KEY raises ValueError)
- Add: tool call detection triggers filler (mock LLM response with tool_use block)
- Add: error recovery test (mock STT failure, verify agent doesn't crash)

### 4. Mocking strategy
- LiveKit SDK objects: mock at class level (`patch("interfaces.voice.plugins.deepgram.STT")`)
- Claude API: mock at httpx level or use `AsyncMock` on the agent's process method
- Don't mock too deep — test behavior, not implementation

## Validation
```bash
uv run pytest -k "not real_api" --tb=short -v
# Expected: all tests pass, voice tests visible in output
uv run pytest -k "not real_api" --tb=short --cov=interfaces/voice
# Expected: coverage report showing meaningful coverage of voice module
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
- Mocking LiveKit agents is non-trivial — accept that some tests will be shallow
- Prioritize testing YOUR code (filler, config validation, error handling) over testing SDK behavior
- If a test is fragile or flaky, mark it and document why rather than removing it
- Update CLAUDE.md after merge with voice integration status

## Post-Implementation Updates
[Agent fills after completing step]