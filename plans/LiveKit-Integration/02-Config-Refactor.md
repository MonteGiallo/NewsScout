# Step 02: Config Refactor

## Goal
Make adapter-specific config fields optional so voice adapter runs without Telegram keys and vice versa. Each adapter validates its own required config at startup.

## Previous Context
Depends on: 01-Quick-Fixes

## Files
- `shared/config.py` (modify: make adapter fields Optional)
- `interfaces/telegram/bot.py` (modify: add startup validation)
- `interfaces/voice/worker.py` (modify: add startup validation)
- `tests/conftest.py` (modify: update env var mocking if needed)
- `.env.example` (modify: document which vars are per-adapter)

## Pre-Verification
```bash
cd ~/projects/newsscout
uv run pytest -k "not real_api" --tb=short
# Expected: all pass
```

## Implementation

### 1. Modify shared/config.py
Make these fields Optional with None default:
- `telegram_bot_token: Optional[str] = None`
- `tavily_api_key: Optional[str] = None`
- `news_api_key: Optional[str] = None`

Keep as required:
- `anthropic_api_key: str` (needed by ALL adapters)

LiveKit fields already Optional — no change needed.

### 2. Add validation function
In `shared/config.py`, add:
```python
def validate_adapter_config(adapter: str) -> None:
    """Validate required config for a specific adapter. Raises ValueError if missing."""
    required = {
        "telegram": ["telegram_bot_token", "tavily_api_key", "news_api_key"],
        "voice": ["livekit_api_key", "livekit_api_secret", "livekit_url", "deepgram_api_key"],
    }
    missing = [f for f in required.get(adapter, []) if getattr(settings, f) is None]
    if missing:
        raise ValueError(f"{adapter} adapter requires: {', '.join(missing)}")
```

### 3. Add validation call in bot.py
At the top of `main()`, before any bot initialization:
```python
from shared.config import validate_adapter_config
validate_adapter_config("telegram")
```

### 4. Add validation call in worker.py
At module level or in entrypoint, before LiveKit agent starts:
```python
from shared.config import validate_adapter_config
validate_adapter_config("voice")
```

### 5. Update .env.example
Add comments grouping variables by adapter:
```
# === REQUIRED (all adapters) ===
# ANTHROPIC_API_KEY=

# === TELEGRAM ADAPTER ===
# TELEGRAM_BOT_TOKEN=
# TAVILY_API_KEY=
# NEWS_API_KEY=

# === VOICE ADAPTER (optional for telegram-only) ===
# LIVEKIT_API_KEY=
# LIVEKIT_API_SECRET=
# LIVEKIT_URL=
# DEEPGRAM_API_KEY=
```

### 6. Update test conftest
Verify `tests/conftest.py` still sets required env vars. Since telegram fields are now Optional, tests that don't test telegram don't need TELEGRAM_BOT_TOKEN. But env vars set in conftest won't break anything — just ensure no test relies on config validation raising for missing Optional fields.

## Validation
```bash
uv run pytest -k "not real_api" --tb=short
# Expected: all tests pass

# Manual check: remove TELEGRAM_BOT_TOKEN from .env, try running voice worker
# Expected: voice worker starts (doesn't need telegram token)
# Restore TELEGRAM_BOT_TOKEN after test
```

## Clean State
```bash
git add -A && git commit -m "feat(voice): config refactor — optional adapter fields, per-adapter validation"
```

## Notes
- This is the most delicate step — touching config affects everything
- Run full test suite multiple times if unsure
- If any test hardcodes config expectations, update it
- Step 03 needs this to run voice adapter without telegram keys

## Post-Implementation Updates
[Agent fills after completing step]