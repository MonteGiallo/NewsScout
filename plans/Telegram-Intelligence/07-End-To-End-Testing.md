# Step 07: End-to-End Testing

## Goal
Create integration test suite that validates full workflow: user follows topic → notification triggered → article sent → deduplication works → no duplicates on restart.

## Previous Context
Depends on: Steps 05-06 (memory + notifications complete)
Validates: Entire Telegram intelligence interface

## Files
- `tests/integration/test_e2e_workflow.py` (create): Full flow tests
- `tests/integration/conftest.py` (create): Shared fixtures (mock bot, Tavily)
- `pyproject.toml` (modify): Add pytest-asyncio, pytest-mock
- `.github/workflows/test.yml` (optional create): CI pipeline

## Pre-Verification
```bash
git log --oneline -2  # Expect: step 05 + step 06 commits
uv run pytest -v  # Expect: All unit tests pass
uv run python -m interfaces.telegram.bot  # Bot functional
```

## Implementation

### Add Dependencies
```bash
uv add --dev "pytest-asyncio>=0.23.0,<0.24.0"
uv add --dev "pytest-mock>=3.12.0,<3.13.0"
```

### Create Integration Test Fixtures
`tests/integration/conftest.py`:
```python
import pytest
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path
import aiosqlite

@pytest.fixture
async def test_db(tmp_path):
    """Temporary database for integration tests"""
    import memory.user_store as store
    original_path = store.DB_PATH
    store.DB_PATH = tmp_path / "test_integration.db"
    await store.init_db()
    yield store.DB_PATH
    store.DB_PATH = original_path

@pytest.fixture
def mock_bot():
    """Mock aiogram Bot with send_message tracking"""
    bot = AsyncMock()
    bot.send_message = AsyncMock()
    return bot

@pytest.fixture
def mock_tavily_search(mocker):
    """Mock Tavily API responses"""
    mock_search = mocker.patch("interfaces.telegram.notifications.search_news")
    mock_search.return_value = [
        {
            "title": "Python 3.13 Released",
            "url": "https://python.org/news/3.13",
            "snippet": "New features include performance improvements..."
        },
        {
            "title": "AI Regulation Updates",
            "url": "https://news.example.com/ai-reg",
            "snippet": "EU announces new guidelines..."
        }
    ]
    return mock_search
```

### Create E2E Test Suite
`tests/integration/test_e2e_workflow.py`:

**Test 1: Full follow-notify-dedup cycle**
```python
@pytest.mark.asyncio
async def test_follow_notify_deduplicate_cycle(test_db, mock_bot, mock_tavily_search):
    """Simulate user following topic and receiving non-duplicate notifications"""
    from memory.user_store import follow_topic, get_followed_topics
    from interfaces.telegram.notifications import check_notifications
    
    user_id = 123456
    
    # User follows topic
    result = await follow_topic(user_id, "Python")
    assert result is True
    
    # Verify topic stored
    topics = await get_followed_topics(user_id)
    assert "Python" in topics
    
    # Trigger notification check
    await check_notifications(mock_bot)
    
    # Verify notification sent
    assert mock_bot.send_message.call_count == 2  # 2 articles from mock_tavily_search
    first_call = mock_bot.send_message.call_args_list[0]
    assert first_call[0][0] == user_id  # telegram_id
    assert "Python 3.13" in first_call[0][1]  # message contains article title
    
    # Second notification check (simulate 30min later)
    mock_bot.reset_mock()
    await check_notifications(mock_bot)
    
    # Verify NO duplicate sends
    assert mock_bot.send_message.call_count == 0
```

**Test 2: Multiple users, different topics**
```python
@pytest.mark.asyncio
async def test_multiple_users_different_topics(test_db, mock_bot, mock_tavily_search):
    """Verify notifications target correct users for their topics"""
    from memory.user_store import follow_topic
    from interfaces.telegram.notifications import check_notifications
    
    user_a = 111111
    user_b = 222222
    
    await follow_topic(user_a, "Python")
    await follow_topic(user_b, "AI Regulation")
    
    await check_notifications(mock_bot)
    
    # Verify both users received notifications
    calls = mock_bot.send_message.call_args_list
    user_ids = [call[0][0] for call in calls]
    assert user_a in user_ids
    assert user_b in user_ids
    
    # Verify topic-specific content
    messages = [call[0][1] for call in calls]
    assert any("Python" in msg for msg in messages)
    assert any("AI Regulation" in msg for msg in messages)
```

**Test 3: Unfollow removes from notification loop**
```python
@pytest.mark.asyncio
async def test_unfollow_stops_notifications(test_db, mock_bot, mock_tavily_search):
    """Verify unfollowed topics don't send notifications"""
    from memory.user_store import follow_topic, unfollow_topic
    from interfaces.telegram.notifications import check_notifications
    
    user_id = 123456
    
    await follow_topic(user_id, "Python")
    await check_notifications(mock_bot)
    initial_count = mock_bot.send_message.call_count
    assert initial_count > 0
    
    # Unfollow
    await unfollow_topic(user_id, "Python")
    
    # New notification check
    mock_bot.reset_mock()
    await check_notifications(mock_bot)
    
    # Verify no notifications sent
    assert mock_bot.send_message.call_count == 0
```

**Test 4: Database persistence across restarts**
```python
@pytest.mark.asyncio
async def test_memory_persists_across_restarts(test_db):
    """Verify followed topics and seen news survive bot restart"""
    from memory.user_store import follow_topic, get_followed_topics, mark_news_seen, is_news_seen
    
    user_id = 123456
    topic = "Python"
    url = "https://example.com/article"
    
    # Initial state
    await follow_topic(user_id, topic)
    await mark_news_seen(user_id, url)
    
    # Simulate restart (new connection)
    topics = await get_followed_topics(user_id)
    assert topic in topics
    
    seen = await is_news_seen(user_id, url)
    assert seen is True
```

### Optional: CI Pipeline
`.github/workflows/test.yml`:
```yaml
name: Test Suite

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Install uv
        run: pip install uv
      - name: Install dependencies
        run: uv sync
      - name: Run tests
        run: uv run pytest -v --cov=interfaces --cov=memory
```

## Validation

### Run Full Test Suite
```bash
# Integration tests only
uv run pytest tests/integration/ -v
# Expect: 4 tests pass (follow_notify_deduplicate, multiple_users, unfollow_stops, memory_persists)

# All tests
uv run pytest -v
# Expect: All unit + integration tests pass

# Coverage report
uv run pytest --cov=interfaces.telegram --cov=memory --cov-report=term
# Expect: >80% coverage on memory, notifications modules
```

### Manual End-to-End Verification
```bash
# Clean DB
rm memory/newsscout.db

# Start bot
uv run python -m interfaces.telegram.bot
```

In Telegram (full user journey):
1. Send `/start`
2. Send `/follow Rust programming`
3. Send `/list` → Verify "Rust programming" shown
4. Wait for notification (or temporarily set interval to 1min)
5. Receive notification with Rust articles
6. Restart bot (Ctrl+C, then restart)
7. Send `/list` → Verify "Rust programming" still there
8. Wait for next notification interval
9. Verify NO duplicate articles from first notification
10. Send `/unfollow Rust programming`
11. Wait for next interval
12. Verify NO notifications arrive

## Clean State
```bash
git add .
git commit -m "test(telegram): step 07 - end-to-end integration tests"

# Merge to main if all tests pass
git checkout main
git merge feature/telegram-bot
git push origin main
```

## Notes

**Test Isolation**:
- Each test uses tmp_path fixture (no shared state)
- Mock Tavily prevents real API calls
- Mock bot prevents real Telegram sends

**Coverage Gaps** (acceptable for now):
- Real Tavily API integration (requires API key in CI)
- Real Telegram API (requires bot token in CI)
- Error handling edge cases (DB corruption, network failures)

**Future Test Additions**:
- Load testing (100+ users, 1000+ topics)
- Rate limit handling
- Concurrent notification sends
- Notification formatting quality

**CI Integration**:
- If using GitHub Actions, add secrets for TAVILY_API_KEY (for optional real API tests)
- Consider nightly runs with real APIs vs mocked PR checks

## Post-Implementation Updates

### Implementation Summary
- **Date**: 2026-02-11
- **Files Created**:
  - `tests/integration/__init__.py`
  - `tests/integration/conftest.py` (3 fixtures: test_db, mock_bot, mock_tavily_search)
  - `tests/integration/test_e2e_workflow.py` (4 tests)
- **Dependencies**: Already installed (pytest-asyncio 1.3.0, pytest-mock 3.15.1)
- **Test Results**: All 46 tests pass (42 baseline + 4 new integration)

### Key Learnings

**1. Python Import Gotcha: Static Binding of Module Variables**

**Problem**: The `test_db` fixture initially patched only `memory.user_store.DB_PATH`, but `notifications.py` uses:
```python
from memory.user_store import DB_PATH
```

This creates a **local copy** of `DB_PATH` in the `notifications` namespace at import time. When the fixture modifies `memory.user_store.DB_PATH`, `notifications.DB_PATH` remains unchanged → tests used production DB instead of temp DB.

**Solution**: Patch `DB_PATH` in **both modules**:
```python
import memory.user_store as store
import interfaces.telegram.notifications as notifications

test_db_path = tmp_path / "test_integration.db"
store.DB_PATH = test_db_path
notifications.DB_PATH = test_db_path  # Critical!
```

**Lesson**: When using `from X import Y`, the imported name is a **copy**, not a dynamic reference. For test fixtures that modify module-level variables, patch ALL modules that import the variable.

**2. Async Fixtures Require pytest_asyncio Decorator**

**Problem**: Initial fixture used `@pytest.fixture` for an async fixture, causing errors:
```
PytestRemovedIn9Warning: requested an async fixture, with no plugin or hook that handled it
```

**Solution**: Use `@pytest_asyncio.fixture` instead:
```python
import pytest_asyncio

@pytest_asyncio.fixture  # NOT @pytest.fixture
async def test_db(tmp_path):
    ...
```

**Lesson**: With `pytest-asyncio` in STRICT mode (configured in pyproject.toml), async fixtures MUST use `@pytest_asyncio.fixture`.

**3. Mocking Async Functions Requires AsyncMock**

**Problem**: Using `mocker.patch()` without `new_callable=AsyncMock` for `search_news()` (async function) didn't work correctly.

**Solution**: Explicitly use `AsyncMock`:
```python
from unittest.mock import AsyncMock

mock_search = mocker.patch(
    "interfaces.telegram.notifications.search_news",
    new_callable=AsyncMock  # Critical for async functions
)
mock_search.return_value = {...}  # This now works correctly with await
```

**Lesson**: For async functions, always use `new_callable=AsyncMock` to ensure proper coroutine behavior.

**4. Foreign Key Constraints Require User Registration**

**Problem**: Initial tests called `follow_topic()` without first calling `add_user()`, which could violate foreign key constraints (though SQLite doesn't enforce them by default).

**Solution**: Always register users before following topics:
```python
await add_user(user_id)  # Register user first
await follow_topic(user_id, "Python")  # Then follow topic
```

**Lesson**: Respect data model integrity even when constraints aren't enforced. Tests should follow the same flow as production code (where `/start` registers users before `/follow`).

### Test Coverage Achieved

**Integration Tests (4 tests)**:
1. `test_follow_notify_deduplicate_cycle`: Full workflow with deduplication ✅
2. `test_multiple_users_different_topics`: Multi-user notification targeting ✅
3. `test_unfollow_stops_notifications`: Unfollow removes from notification loop ✅
4. `test_memory_persists_across_restarts`: Database persistence verification ✅

**Total Test Count**: 46 passing (42 unit + 4 integration)

### Coverage Gaps (Acceptable for Step 07)

As noted in the original plan, these remain acceptable gaps:
- Real Tavily API integration (would require API key in CI)
- Real Telegram API (would require bot token in CI)
- Error handling edge cases (DB corruption, network failures)
- Load testing (100+ users, 1000+ topics)
- Rate limit handling
- Concurrent notification sends

These can be addressed in future steps if/when needed for production deployment.

### Recommendations for Future Work

1. **CI/CD Integration**: Add GitHub Actions workflow to run tests on PRs (template provided in step plan but not implemented)
2. **Coverage Reporting**: Consider adding `--cov` to CI pipeline to track coverage percentage
3. **Real API Testing**: Add optional "smoke tests" that use real Tavily/Telegram APIs (marked with `@pytest.mark.real_api` and skipped by default)
4. **Performance Benchmarks**: Add timing assertions to ensure notification checks complete within acceptable time (e.g., <5s for 100 users)

### Step Completion Checklist

- ✅ Pre-verification passed (steps 05-06 committed, 42 tests passing)
- ✅ Integration test directory created
- ✅ Shared fixtures implemented (test_db, mock_bot, mock_tavily_search)
- ✅ 4 E2E tests implemented and passing
- ✅ Full test suite passes (46 tests, no regressions)
- ✅ Post-implementation learnings documented
- ⏳ Clean state commit (next step)

**Status**: Step 07 implementation complete. Ready for commit and merge to main.