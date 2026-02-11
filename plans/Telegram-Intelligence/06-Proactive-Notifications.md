# Step 06: Proactive Notifications

## Goal
Implement background scheduler that polls Tavily for news on followed topics and sends Telegram notifications. Deduplicates using `seen_news` table from Step 05.

## Previous Context
Depends on: Step 05 (memory module complete, `get_followed_topics`, `mark_news_seen`, `is_news_seen` available)
Builds on: Steps 02-03 (Tavily integration, Haiku agentic loop)

## Files
- `interfaces/telegram/notifications.py` (create): Scheduler + notification logic
- `interfaces/telegram/bot.py` (modify): Start scheduler in main()
- `agent/prompts.py` (modify): Add notification formatting prompt
- `pyproject.toml` (modify): Add APScheduler dependency
- `tests/notifications/test_scheduler.py` (create): Mock Tavily responses

## Pre-Verification
```bash
git log --oneline -1  # Expect: "feat(telegram): step 05 - local memory"
uv run pytest -v  # Expect: All tests pass (including memory tests)
uv run python -m interfaces.telegram.bot  # Verify bot still starts
```

## Implementation

### Add Dependency
```bash
uv add "APScheduler>=3.10.0,<3.11.0"
```

### Create Notification Module
`interfaces/telegram/notifications.py`:

**Imports**:
- `apscheduler.schedulers.asyncio.AsyncIOScheduler`
- `logging`, `asyncio`
- `from memory.user_store import get_followed_topics, mark_news_seen, is_news_seen`
- `from tools.tavily_search import search_news` (or equivalent Tavily wrapper)
- `from anthropic import AsyncAnthropic`

**Setup**:
```python
logger = logging.getLogger(__name__)
client = AsyncAnthropic()  # From config
```

**Functions**:

1. `async def fetch_news_for_topic(topic: str) -> list[dict]`:
   - Call Tavily search with query=topic, max_results=5
   - Return list of dicts: `[{"title": str, "url": str, "snippet": str}, ...]`
   - Log search execution

2. `async def format_notification(topic: str, articles: list[dict]) -> str`:
   - Use Haiku to format articles into conversational notification
   - System prompt: "Format news articles for topic '{topic}' into concise Telegram message. Include article titles and key points. Max 300 words."
   - Return formatted text

3. `async def send_notification(bot, telegram_id: int, topic: str, article: dict)`:
   - Check `if await is_news_seen(telegram_id, article["url"]): return`
   - Format message: `f"📰 New on '{topic}':\n\n{article['title']}\n{article['snippet']}\n\n🔗 {article['url']}"`
   - Send via `bot.send_message(telegram_id, message)`
   - Call `await mark_news_seen(telegram_id, article["url"])`
   - Log notification sent

4. `async def check_notifications(bot)`:
   - Get all users from DB: `SELECT DISTINCT telegram_id FROM followed_topics`
   - For each user:
     - Get `topics = await get_followed_topics(telegram_id)`
     - For each topic:
       - `articles = await fetch_news_for_topic(topic)`
       - For each article:
         - `await send_notification(bot, telegram_id, topic, article)`
   - Log: "Notification check complete: {count} users, {topics_count} topics"

5. `def start_scheduler(bot) -> AsyncIOScheduler`:
   - Create AsyncIOScheduler
   - Add job: `scheduler.add_job(check_notifications, "interval", minutes=30, args=[bot])`
   - Start scheduler
   - Log: "Notification scheduler started (30min interval)"
   - Return scheduler

Error handling: Wrap `check_notifications` body in try-except, log errors but don't crash scheduler.

### Modify Bot Entry Point
`interfaces/telegram/bot.py`:
- Import: `from interfaces.telegram.notifications import start_scheduler`
- Modify `main()`:
  - After `await init_db()`, add `scheduler = start_scheduler(bot)`
  - Before `await dp.start_polling(bot)`, log "Starting bot with notification scheduler"

### Add Notification Prompt
`agent/prompts.py`:
```python
NOTIFICATION_FORMAT_PROMPT = """Format these news articles for a Telegram notification.

Topic: {topic}
Articles: {articles}

Create a concise, engaging message:
- Start with topic context
- List 2-3 key articles with titles
- Keep under 300 words
- Use emojis sparingly (📰 for news, 🔗 for links)
"""
```

Use in `format_notification()` if implementing AI formatting (optional - can defer to simple template).

### Create Scheduler Tests
`tests/notifications/test_scheduler.py`:
```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from interfaces.telegram.notifications import check_notifications, send_notification

@pytest.mark.asyncio
async def test_send_notification_deduplicates(mocker):
    """Verify is_news_seen prevents duplicate sends"""
    bot_mock = AsyncMock()
    
    # Mock memory functions
    mocker.patch("interfaces.telegram.notifications.is_news_seen", return_value=True)
    mark_seen_mock = mocker.patch("interfaces.telegram.notifications.mark_news_seen")
    
    article = {"title": "Test", "url": "http://example.com", "snippet": "News"}
    
    await send_notification(bot_mock, 123, "AI", article)
    
    # Should NOT send if already seen
    bot_mock.send_message.assert_not_called()
    mark_seen_mock.assert_not_called()

@pytest.mark.asyncio
async def test_send_notification_marks_seen(mocker):
    """Verify new articles are marked as seen after send"""
    bot_mock = AsyncMock()
    
    mocker.patch("interfaces.telegram.notifications.is_news_seen", return_value=False)
    mark_seen_mock = mocker.patch("interfaces.telegram.notifications.mark_news_seen")
    
    article = {"title": "Test", "url": "http://example.com", "snippet": "News"}
    
    await send_notification(bot_mock, 123, "AI", article)
    
    bot_mock.send_message.assert_called_once()
    mark_seen_mock.assert_called_once_with(123, "http://example.com")
```

## Validation

### Automated Tests
```bash
uv run pytest tests/notifications/ -v
# Expect: test_send_notification_deduplicates PASSED
#         test_send_notification_marks_seen PASSED

uv run pytest -v  # All tests
```

### Manual Trigger Test
Temporarily modify `start_scheduler()` to use `minutes=1` for testing:
```python
scheduler.add_job(check_notifications, "interval", minutes=1, args=[bot])
```
```bash
uv run python -m interfaces.telegram.bot
```

In Telegram:
1. Send `/follow Python`
2. Wait 1 minute
3. Expect: Notification arrives with recent Python news (if Tavily returns results)
4. Send `/follow Python security` 
5. Wait 1 minute
6. Expect: Notification for Python security topic
7. Restart bot
8. Wait 1 minute
9. Expect: NO duplicate notifications for previously sent articles

Check logs:
```bash
grep "Notification check complete" bot.log
grep "now marked as seen" bot.log
```

### Database Verification
```bash
sqlite3 memory/newsscout.db "SELECT COUNT(*) FROM seen_news;"
# Expect: Count increases after notifications sent

sqlite3 memory/newsscout.db "SELECT news_url FROM seen_news LIMIT 5;"
# Expect: URLs from sent notifications
```

## Clean State
```bash
# Restore scheduler interval to 30 minutes before commit
git add .
git commit -m "feat(telegram): step 06 - proactive notifications with deduplication"
```

## Notes

**Scheduler Behavior**:
- Runs in separate asyncio task (doesn't block bot polling)
- First check happens 30 minutes after bot start
- Errors in `check_notifications` logged but don't crash bot

**Tavily API Limits**:
- Free tier: 1000 searches/month
- If 10 users follow 5 topics each → 50 searches per check
- 30min interval → ~2400 searches/day (exceeds free tier)
- Consider: Increase interval to 2 hours for production

**Notification Format**:
- Simple template used (no LLM formatting) to save API calls
- Step 07 can add AI formatting if desired

**Future Improvements** (defer to later):
- User preferences for notification frequency
- Topic-specific intervals (breaking news vs weekly digest)
- Rich media (article thumbnails)
- Notification grouping (daily digest mode)

## Post-Implementation Updates
[Agent fills after completion]