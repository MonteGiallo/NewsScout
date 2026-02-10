# Telegram Intelligence Bot - General View

## Feature Overview
Build Telegram bot interface sharing NewsScout's agent core, with Tavily real-time search, Fast/Slow intelligence architecture (Haiku for conversation, Sonnet for deep analysis), and local memory for user preferences.

**Why**: Validate intelligence upgrade without voice latency debugging. Test bed for Fast/Slow pattern before porting to voice bot.

**End State**: Self-hosted Telegram bot that responds to queries with real-time news (Tavily), provides quick answers (Haiku), generates deep analysis reports (Sonnet background task), remembers user topics, sends proactive notifications.

## Step Sequence
01-Telegram-Bot-Setup → 02-Tavily-Integration → 03-Connect-Agent-Core → 04-Slow-Lane-Analysis → 05-Local-Memory → 06-Proactive-Notifications → 07-End-To-End-Testing

**Dependencies**:
- 03 requires 01 (bot infrastructure)
- 04 requires 03 (agent integration)
- 05 can parallel with 04
- 06 requires 05 (needs memory)

## Global Rules - USE

**Libraries**:
- aiogram>=3.13.0,<4.0.0 (async Telegram bot framework)
- tavily-python>=0.3.0,<0.4.0 (real-time search API)
- anthropic>=0.18.0,<0.19.0 (Claude SDK - already in project)
- aiosqlite>=0.20.0,<0.21.0 (async SQLite for memory)

**Patterns**:
- Reuse `/agent` and `/tools` with zero modification to core logic
- Interface adapters in `/interfaces/telegram/`
- Fast Lane (Haiku): <500ms response, conversational
- Slow Lane (Sonnet): background asyncio.create_task, push result to chat
- Type hints mandatory (mypy strict mode)
- Error handling: try/except with user-friendly messages, log traceback

**Architecture**:
- `/interfaces/telegram/bot.py`: aiogram dispatcher, command handlers
- `/interfaces/telegram/handlers.py`: message processing logic
- `/tools/tavily_search.py`: new tool following existing tool pattern
- `/agent/core.py`: unchanged (interface-agnostic)
- `/memory/user_store.py`: SQLite CRUD for user data

## Global Rules - AVOID
- Do NOT modify `/agent/core.py` or `/agent/prompts.py` (shared with voice)
- Do NOT use polling (webhook only for production readiness)
- Do NOT hardcode Telegram tokens (use environment variables)
- Do NOT create separate agent instances (share singleton)

## Dependencies
Update `pyproject.toml`:
```toml
aiogram = "^3.13.0"
tavily-python = "^0.3.0"
aiosqlite = "^0.20.0"
```

Install: `uv add aiogram tavily-python aiosqlite`

## Project Context
- **GEMINI.md**: Agent development log (read for architecture decisions)
- **GUIDE.md**: User manual (update with Telegram usage)
- **/agent/core.py**: Existing agent logic (reuse as-is)
- **/tools/**: Tool pattern to follow for Tavily

## Testing

**Per-Step Verification**:
- 01: `uv run python -m interfaces.telegram.bot --dry-run`
- 02: `uv run pytest tests/tools/test_tavily.py`
- 03: Send `/start` to bot, expect greeting
- 04: Send `/analyze AI regulation`, expect "Analyzing..." then report
- 05: Send `/follow Python`, restart bot, verify persistence
- 06: Trigger notification condition, verify push message
- 07: Full user journey (query → analysis → follow → notification)

**Integration Tests**:
- After 03: Bot responds to text queries with Haiku
- After 04: `/analyze` triggers Sonnet background task
- After 06: Notifications sent without user input

**End-to-End**:
```bash
# Start bot
uv run python -m interfaces.telegram.bot

# Test sequence (manual for now)
1. /start → Welcome message
2. "News on AI regulation" → Quick Haiku summary
3. /analyze AI regulation → "Analyzing..." → Sonnet report
4. /follow "Python" → Confirmation
5. Trigger news (simulate or wait) → Proactive notification
```

## Rollback
- Branch: `feature/telegram-bot`
- Commit per step: `git commit -m "feat(telegram): step NN - description"`
- Tag milestones: `git tag telegram-v0.1` after 03, `telegram-v0.2` after 06
- Revert: `git revert <commit>` or `git reset --hard <tag>`

## Notes
- Telegram bot runs separately from voice bot (different entry points, same brain)
- Self-hosted initially (laptop/PC), deployment in future steps
- Tavily free tier: 1000 searches/month (monitor usage in logs)
- Fast/Slow pattern proven in production (Google Search, Cursor) - validate here before voice port