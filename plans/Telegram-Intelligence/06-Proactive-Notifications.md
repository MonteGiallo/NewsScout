# Step 06: Proactive Notifications

## Goal
Implement background task that periodically searches followed topics, identifies new news (using `seen_news` table), and sends push notifications to users. Validates complete intelligence loop.

## Previous Context
Depends on: 05 (memory system), 02 (Tavily search), 03 (message sending).

## Files
- `interfaces/telegram/notifier.py` (create): Background notification logic
- `interfaces/telegram/bot.py` (modify): Launch notifier task
- `config.py` (create at root): Global config (check interval)

## Pre-Verification
```bash
git status  # Expect: step 05 committed
uv run python -m interfaces.telegram.bot  # Bot works with memory
```

## Implementation

### Create Config
`config.py` (at project root):
```python
import os

# Notification settings
NOTIFICATION_CHECK_INTERVAL = int(os.getenv("NOTIFICATION_CHECK_INTERVAL", "300"))  # 5 minutes default
NOTIFICATION_MAX_RESULTS = 3  # News per topic
```

### Create Notifier
`interfaces/telegram/notifier.py`:
```python
import asyncio
import logging
from datetime import datetime
from aiogram import Bot
from tools.tavily_search import search_news
from memory.user_store import get_followed_topics, mark_news_seen, is_news_seen
from config import NOTIFICATION_CHECK_INTERVAL, NOTIFICATION_MAX_RESULTS

logger = logging.getLogger(__name__)

async def check_and_notify(bot: Bot):
    """
    Background task: Check followed topics for new news, send notifications.
    Runs every NOTIFICATION_CHECK_INTERVAL seconds.
    """
    while True:
        try:
            await _check_all_users(bot)
        except Exception as e:
            logger.error(f"Notifier error: {e}", exc_info=True)
        
        await asyncio.sleep(NOTIFICATION_CHECK_INTERVAL)

async def _check_all_users(bot: Bot):
    """Check all users' followed topics."""
    # Get all users with followed topics
    # For MVP: fetch from DB directly (scale later with proper user iterator)
    import aiosqlite
    from memory.user_store import DB_PATH
    
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT DISTINCT telegram_id FROM followed_topics"
        )
        user_ids = [row[0] for row in await cursor.fetchall()]
    
    for user_id in user_ids:
        await _check_user_topics(bot, user_id)

async def _check_user_topics(bot: Bot, telegram_id: int):
    """Check news for one user's followed topics."""
    topics = await get_followed_topics(telegram_id)
    
    for topic in topics:
        result = await search_news(topic, max_results=NOTIFICATION_MAX_RESULTS)
        
        if "error" in result:
            logger.warning(f"Search error for topic '{topic}': {result['error']}")
            continue
        
        new_articles = []
        for article in result.get("results", []):
            url = article.get("url")
            if url and not await is_news_seen(telegram_id, url):
                new_articles.append(article)
                await mark_news_seen(telegram_id, url)
        
        if new_articles:
            await _send_notification(bot, telegram_id, topic, new_articles)

async def _send_notification(bot: Bot, telegram_id: int, topic: str, articles: list):
    """Send notification message with new articles."""
    message = f"🔔 New on '{topic}':\n\n"
    
    for article in articles:
        title = article.get("title", "Untitled")
        url = article.get("url", "")
        snippet = article.get("content", "")[:100]  # First 100 chars
        message += f"• {title}\n{snippet}...\n{url}\n\n"
    
    try:
        await bot.send_message(telegram_id, message)
        logger.info(f"Sent notification to {telegram_id} for topic '{topic}'")
    except Exception as e:
        logger.error(f"Failed to send notification to {telegram_id}: {e}")
```

### Launch Notifier in Bot
`interfaces/telegram/bot.py` (modify main):
```python
from interfaces.telegram.notifier import check_and_notify

async def main():
    logger.info("Initializing database")
    await init_db()
    
    # Launch notifier background task
    logger.info(f"Starting notification checker (interval: {NOTIFICATION_CHECK_INTERVAL}s)")
    asyncio.create_task(check_and_notify(bot))
    
    logger.info("Starting NewsScout Telegram bot")
    await dp.start_polling(bot)
```

## Validation
```bash
# Set short interval for testing
export NOTIFICATION_CHECK_INTERVAL=30  # 30 seconds

# Start bot
uv run python -m interfaces.telegram.bot

# In Telegram
1. Send: /follow "Python 3.13 release"
2. Wait 30 seconds
3. Expect: Notification if Tavily finds news (may take 1-2 cycles)

# If no notification (topic too specific):
4. Send: /follow "Python"
5. Wait 30 seconds
6. Expect: Notification with 1-3 recent Python news

# Check deduplication:
7. Wait another 30 seconds
8. Expect: No duplicate notifications (same URLs marked as seen)

# Logs should show:
# "Starting notification checker (interval: 30s)"
# "Sent notification to [id] for topic 'Python'"
```

Production setting:
```bash
# In .env for production
NOTIFICATION_CHECK_INTERVAL=1800  # 30 minutes
```

## Clean State
```bash
git add .
git commit -m "feat(telegram): step 06 - proactive notifications"
```

## Notes
- Notifier runs forever in background (`while True`)
- Uses `seen_news` table to prevent duplicates
- Check interval: 5 minutes default, 30 minutes recommended for production
- Tavily free tier: 1000 searches/month (3 topics × 48 checks/day = 144/day)
- Scale considerations: For >100 users, batch searches or use message queue
- Step 07 adds end-to-end testing