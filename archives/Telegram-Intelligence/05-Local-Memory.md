# Step 05: Local Memory (SQLite User Store)

## Goal
Implement SQLite-based user memory to track followed topics and seen news. Enables `/follow`, `/unfollow`, `/list` commands. Provides deduplication infrastructure for Step 06 notifications.

## Previous Context
Depends on: Steps 01-04 (bot functional, Tavily integration working)
Parallel with: None (foundation for 06)

## Files
- `memory/__init__.py` (create)
- `memory/user_store.py` (create): SQLite CRUD operations with logging
- `memory/schema.sql` (create): Database schema
- `interfaces/telegram/bot.py` (modify): Add command handlers, init_db() on startup
- `tests/memory/test_user_store.py` (create): Happy path smoke tests
- `pyproject.toml` (modify): Add aiosqlite dependency

## Pre-Verification
```bash
pwd  # Expect: ~/projects/personal/NewsScout
git status  # Expect: clean working tree, branch feature/telegram-bot
uv run pytest -k "not real_api" -v  # Expect: 34 passed
```

## Implementation

### Add Dependency
```bash
uv add "aiosqlite>=0.19.0,<0.20.0"
```

### Create Database Schema
`memory/schema.sql`:
```sql
CREATE TABLE IF NOT EXISTS users (
    telegram_id INTEGER PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_interaction TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS followed_topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER NOT NULL,
    topic TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id),
    UNIQUE(telegram_id, topic)
);

CREATE TABLE IF NOT EXISTS seen_news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER NOT NULL,
    news_url TEXT NOT NULL,
    seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id),
    UNIQUE(telegram_id, news_url)
);
```

### Create User Store Module
`memory/__init__.py`:
```python
"""User memory persistence for NewsScout."""
```

`memory/user_store.py`:
- Import: `aiosqlite`, `logging`, `Path`
- Setup: `logger = logging.getLogger(__name__)`, `DB_PATH = Path(__file__).parent / "newsscout.db"`
- Functions (all async, type-hinted):
  - `init_db() -> None`: Execute schema.sql, log success
  - `add_user(telegram_id: int) -> None`: INSERT OR IGNORE, log new user
  - `follow_topic(telegram_id: int, topic: str) -> bool`: Try INSERT, catch IntegrityError (duplicate), log state change, return True/False
  - `unfollow_topic(telegram_id: int, topic: str) -> bool`: DELETE, check rowcount, log if removed, return True/False
  - `get_followed_topics(telegram_id: int) -> list[str]`: SELECT topic ORDER BY created_at, return list
  - `mark_news_seen(telegram_id: int, news_url: str) -> None`: INSERT OR IGNORE, log marking (for Step 06)
  - `is_news_seen(telegram_id: int, news_url: str) -> bool`: SELECT 1, return bool (for Step 06)

Error handling: Catch only `aiosqlite.IntegrityError` in follow_topic. Other exceptions propagate (fail fast).

Logging examples:
```python
logger.info(f"User {telegram_id} now follows '{topic}'")
logger.debug(f"User {telegram_id} already follows '{topic}'")
logger.info(f"User {telegram_id} unfollowed '{topic}'")
```

### Modify Bot Entry Point
`interfaces/telegram/bot.py`:
- Import: `from memory.user_store import init_db, add_user, follow_topic, unfollow_topic, get_followed_topics`
- Modify `main()` function: Add `await init_db()` before `dp.start_polling(bot)`, log "Database initialized"
- Modify `/start` handler: Add `await add_user(message.from_user.id)`, update help text to include memory commands
- Add command handlers:
  - `/follow`: Parse topic from message.text, validate non-empty, call follow_topic(), send success/duplicate message
  - `/unfollow`: Parse topic, call unfollow_topic(), send success/not-following message
  - `/list`: Call get_followed_topics(), format as bullet list or "Not following any topics" message

Help text example:
```
Commands:
/follow [topic] - Track topic for notifications
/unfollow [topic] - Stop tracking
/list - Show followed topics
/analyze [topic] - Deep analysis (10-15s)

Or send query for quick answer.
```

### Create Smoke Tests
`tests/memory/test_user_store.py`:
```python
import pytest
import aiosqlite
from pathlib import Path
from memory.user_store import init_db, follow_topic, unfollow_topic, get_followed_topics

@pytest.fixture
async def test_db(tmp_path):
    """Override DB_PATH with temp file"""
    import memory.user_store as store
    original_path = store.DB_PATH
    store.DB_PATH = tmp_path / "test.db"
    await init_db()
    yield store.DB_PATH
    store.DB_PATH = original_path  # Restore

@pytest.mark.asyncio
async def test_follow_unfollow_cycle(test_db):
    """Verify basic workflow: follow → list → unfollow"""
    user_id = 123456
    
    # Follow topic
    result = await follow_topic(user_id, "AI")
    assert result is True
    
    # Verify in list
    topics = await get_followed_topics(user_id)
    assert "AI" in topics
    
    # Follow duplicate (should fail)
    result = await follow_topic(user_id, "AI")
    assert result is False
    
    # Unfollow
    result = await unfollow_topic(user_id, "AI")
    assert result is True
    
    # Verify removed
    topics = await get_followed_topics(user_id)
    assert "AI" not in topics
```

## Validation

### Automated Tests
```bash
uv run pytest tests/memory/test_user_store.py -v
# Expect: test_follow_unfollow_cycle PASSED

uv run pytest -k "not real_api" -v
# Expect: All tests (34 + new memory tests) pass
```

### Manual Telegram Flow
```bash
uv run python -m interfaces.telegram.bot
```

In Telegram:
1. Send: `/follow Python`
   - Expect: "✅ Now following 'Python'. You'll get notifications for new articles."
2. Send: `/follow AI regulation`
   - Expect: Success message
3. Send: `/list`
   - Expect: "📋 Following topics:\n• Python\n• AI regulation"
4. Send: `/follow Python` (duplicate)
   - Expect: "Already following 'Python'."
5. Send: `/unfollow Python`
   - Expect: "❌ Unfollowed 'Python'."
6. Send: `/list`
   - Expect: Only "• AI regulation"
7. Stop bot (Ctrl+C), restart, send `/list`
   - Expect: "AI regulation" persists (SQLite file saved)

### Check Database File
```bash
ls -lh memory/newsscout.db
# Expect: File exists, size ~12KB

sqlite3 memory/newsscout.db "SELECT * FROM followed_topics;"
# Expect: Rows matching manual test
```

## Clean State
```bash
git add .
git commit -m "feat(telegram): step 05 - local memory with SQLite"
uv run python -m interfaces.telegram.bot  # Smoke test: bot starts, /start works
```

## Notes

**Database Location**: `memory/newsscout.db` (add to `.gitignore` if not already)

**Future Step 06 Uses**:
- `get_followed_topics()`: Poll all users for notification targets
- `is_news_seen()` / `mark_news_seen()`: Deduplication logic

**Logging Output**: Check console for `logger.info()` messages during manual testing

**Edge Cases** (not handled in Step 05):
- Topic name normalization (case sensitivity)
- Max topics per user limit
- DB migration for schema changes
These defer to future steps if needed.

## Post-Implementation Updates

**Implementation completed**: 2026-02-11

**Key Learnings**:

1. **pytest-asyncio STRICT mode**: Async fixtures MUST use `@pytest_asyncio.fixture` decorator instead of `@pytest.fixture`. Regular `@pytest.fixture` on async functions causes "requested an async fixture with no plugin that handled it" error.

2. **Test isolation**: Existing `test_cmd_start_sends_welcome` needed update to mock `add_user()` call. Pattern: use `with patch("module.function", new_callable=AsyncMock)` for async functions in handler tests.

3. **DB file location**: `memory/newsscout.db` created successfully on first `init_db()` call. File size ~28 KB after initialization (empty tables).

4. **Import pattern**: Bot imports memory functions at top-level, but tests mock them to avoid DB dependency in unit tests. Integration tests (Step 07) will test actual DB operations.

5. **Command order in bot.py**: New commands (`/follow`, `/unfollow`, `/list`) placed BEFORE catch-all `@dp.message()` handler to prevent them from being intercepted.

**Files modified**:
- `memory/` (new): `__init__.py`, `schema.sql`, `user_store.py`
- `tests/memory/` (new): `__init__.py`, `test_user_store.py`
- `.gitignore`: Added `memory/newsscout.db` and `memory/*.db`
- `interfaces/telegram/bot.py`: Added imports, 3 new command handlers, `init_db()` call in `main()`
- `tests/interfaces/telegram/test_bot.py`: Mocked `add_user()` in existing test
- `pyproject.toml` + `uv.lock`: Added `aiosqlite==0.19.0`

**Test results**: 38 passed (34 existing + 4 new memory tests)

**Next step ready**: Yes. Memory infrastructure complete for Step 06 proactive notifications.