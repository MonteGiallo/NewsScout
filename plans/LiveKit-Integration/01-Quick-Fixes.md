# Step 01: Quick Fixes

## Goal
Align voice adapter code with project standards before any architectural work. Fix deprecated model, replace print with logging, remove dead dependency.

## Previous Context
Depends on: none (first step)

## Files
- `interfaces/voice/worker.py` (modify: model string, print→logging)
- `interfaces/voice/plugins.py` (modify: print→logging if present)
- `interfaces/voice/prompts.py` (modify: print→logging if present)
- `pyproject.toml` (modify: remove livekit-plugins-openai)

## Pre-Verification
```bash
cd ~/projects/newsscout
git checkout -b feat/livekit-integration
uv run pytest -k "not real_api" --tb=short
# Expected: all tests pass, clean working tree
```

## Implementation

### 1. Fix deprecated model in worker.py
- Find `"claude-3-5-haiku-latest"` or any old model string
- Replace with `"claude-haiku-4-5-20251001"`

### 2. Replace print() with structured logging
- In every file under `interfaces/voice/`:
  - Add `import logging` and `logger = logging.getLogger(__name__)` at module level
  - Replace `print(...)` with appropriate `logger.info(...)`, `logger.error(...)`, `logger.debug(...)`
  - Use structured format: `logger.info("Message", extra={"key": value})`

### 3. Remove dead dependency
```bash
uv remove livekit-plugins-openai
```
- Verify no file imports from it: `grep -r "livekit-plugins-openai\|livekit.plugins.openai" --include="*.py"`

## Validation
```bash
uv run pytest -k "not real_api" --tb=short
# Expected: all tests pass
grep -r "print(" interfaces/voice/ --include="*.py"
# Expected: no output (no remaining print statements)
grep -r "claude-3" interfaces/voice/ --include="*.py"
# Expected: no output (no old model strings)
```

## Clean State
```bash
git add -A && git commit -m "feat(voice): quick fixes — model, logging, remove dead dep"
```

## Notes
- Do NOT change any logic or architecture — only cosmetic/standards alignment
- Step 02 builds on this clean baseline

## Post-Implementation Updates
[Agent fills after completing step]