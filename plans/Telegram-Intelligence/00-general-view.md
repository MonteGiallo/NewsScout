# NewsScout Telegram Intelligence - Implementation Roadmap

## Feature Overview
Telegram bot interface for NewsScout AI agent with memory persistence and proactive notifications. Shares core agent logic with voice bot (LiveKit), adds Telegram-specific commands and background notification system.

## End State
- Users follow topics via `/follow [topic]`
- SQLite stores user preferences and seen news
- Background scheduler sends new articles for followed topics
- Deduplication prevents repeat notifications
- Fast lane (Haiku) + Slow lane (Sonnet) from Steps 01-04 remain functional

## Step Sequence
```
05-Local-Memory → 06-Proactive-Notifications → 07-End-To-End-Testing
```

**05-Local-Memory**: SQLite schema + CRUD + Telegram commands (foundation)
**06-Proactive-Notifications**: APScheduler + Tavily polling + deduplication (builds on 05)
**07-End-To-End-Testing**: Mock Telegram/Tavily + full flow validation (validates 05+06)

## Global Rules - USE

**Libraries**:
```
aiosqlite>=0.19.0,<0.20.0      # Async SQLite (Step 05)
APScheduler>=3.10.0,<3.11.0    # Background tasks (Step 06)
pytest-asyncio>=0.23.0,<0.24.0 # Async test support (Step 07)
pytest-mock>=3.12.0,<3.13.0    # Mock fixtures (Step 07)
```

**Patterns**:
- DDD architecture: `/agent` (shared), `/interfaces/telegram` (bot-specific), `/memory` (persistence)
- Async everywhere: aiosqlite, aiogram, AsyncAnthropic
- Type hints: all functions return-annotated (mypy-compatible)
- Error handling: fail fast with logging (IntegrityError only exception caught)
- Logging: `logger.info()` for state changes, `logger.debug()` for queries

**Architecture**:
- NO modifications to `/agent/core.py` (shared with voice bot)
- Memory module independent (can swap SQLite → PostgreSQL later)
- Notification scheduler separate from bot polling loop

## Global Rules - AVOID

**Libraries**:
- `pip` directly: use `uv add` only (project uses uv)
- `asyncpg` / `motor`: overkill for local SQLite
- `celery`: too heavyweight vs APScheduler

**Patterns**:
- Modifying agent core: breaks voice bot
- Blocking I/O: breaks aiogram event loop
- Global state without locks: race conditions in notifications

## Dependencies

**Existing** (from Steps 01-04):
```
python = ">=3.12"
aiogram = "^3.24.0"
anthropic = "^0.40.0"
tavily-python = "^0.5.0"
python-dotenv = "^1.0.1"
```

**New** (add per step):
```
# Step 05
aiosqlite>=0.19.0,<0.20.0

# Step 06
APScheduler>=3.10.0,<3.11.0

# Step 07
pytest-asyncio>=0.23.0,<0.24.0
pytest-mock>=3.12.0,<3.13.0
```

Update: `pyproject.toml` via `uv add [package]`

## Project Context

**Key Files**:
- `interfaces/telegram/bot.py`: Entry point, command handlers
- `interfaces/telegram/handlers.py`: Fast/Slow lane logic (200 lines)
- `agent/tools_registry.py`: Claude function calling schemas
- `tools/tavily_search.py`: Tavily API wrapper

**Agent Logs** (for context):
- Check GEMINI.md / CLAUDE.md for past decisions
- Steps 01-04 logs show Fast/Slow lane implementation patterns

**Current State**:
- Branch: `feature/telegram-bot`
- Tests: 34 passing (pytest -k "not real_api")
- Bot functional: /start, /analyze, text queries

## Testing Strategy

**Per-Step Validation**:
- Step 05: Manual Telegram commands → check DB persistence after restart
- Step 06: Trigger notification manually → verify dedup logic
- Step 07: Automated pytest suite

**Integration Milestones**:
- After 05: DB operations don't break existing bot
- After 06: Notifications send without blocking polling loop
- After 07: Full flow (follow → notify → dedup) tested end-to-end

**Success Criteria**:
```bash
# After Step 05
uv run pytest  # All 34 tests + new memory tests pass
uv run python -m interfaces.telegram.bot
# /follow AI → /list shows "AI" → restart bot → /list still shows "AI"

# After Step 06
# Background notification arrives for followed topic

# After Step 07
uv run pytest tests/integration/  # E2E tests pass
```

## Rollback Strategy

**Git Workflow**:
```bash
# Before each step
git status  # Expect: clean working tree
git checkout feature/telegram-bot

# After each step
git add .
git commit -m "feat(telegram): step NN - description"

# If step fails
git reset --hard HEAD  # Clean slate
```

**Branch Protection**:
- Only merge to main after Step 07 passes
- Keep `feature/telegram-bot` as integration branch

## Notes

**Step Dependencies**:
- 06 requires 05 complete (uses get_followed_topics, mark_news_seen)
- 07 requires 05+06 complete (tests full workflow)

**Shared Logic**:
- Agent core (`/agent`) unchanged across all steps
- Tavily search tool reused for notifications (Step 06)

**Production Readiness**:
- Steps 05-07 are local dev only
- No deploy/scaling concerns yet
- Focus: correctness over performance