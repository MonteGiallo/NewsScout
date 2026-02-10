# Step 05: Local Memory (SQLite User Store)

## Goal
Implement SQLite-based user memory to track followed topics, preferences, and last seen news IDs. Enables `/follow`, `/unfollow`, `/list` commands and prevents duplicate notifications.

## Previous Context
Depends on: 03 (bot functional).
Parallel with: 04 (memory independent of analysis).

## Files
- `memory/__init__.py` (create)
- `memory/user_store.py` (create): SQLite CRUD operations
- `memory/schema.sql` (create): Database schema
- `interfaces/telegram/bot.py` (modify): Add memory commands
- `tests/memory/test_user_store.py` (create)

## Pre-Verification
```bash
git status  # Expect: step 04 committed
uv run pytest  # Expect: tests pass
```

## Implementation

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
    telegram_id INTEGER,
    topic TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id),
    UNIQUE(telegram_id, topic)
);

CREATE TABLE IF NOT EXISTS seen_news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER,
    news_url TEXT NOT NULL,
    seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id),
    UNIQUE(telegram_id, news_url)
);
```

### Create User Store
`memory/user_store.py`:
```python
import aiosqlite
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "newsscout.db"

async def init_db():
    """Initialize database with schema."""
    schema_path = Path(__file__).parent / "schema.sql"
    async with aiosqlite.connect(DB_PATH) as db:
        with open(schema_path) as f:
            await db.executescript(f.read())
        await db.commit()

async def add_user(telegram_id: int):
    """Add user if not exists."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (telegram_id) VALUES (?)",
            (telegram_id,)
        )
        await db.commit()

async def follow_topic(telegram_id: int, topic: str):
    """Add topic to user's followed list."""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO followed_topics (telegram_id, topic) VALUES (?, ?)",
                (telegram_id, topic)
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:  # Already following
            return False

async def unfollow_topic(telegram_id: int, topic: str) -> bool:
    """Remove topic from followed list."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM followed_topics WHERE telegram_id = ? AND topic = ?",
            (telegram_id, topic)
        )
        await db.commit()
        return cursor.rowcount > 0

async def get_followed_topics(telegram_id: int) -> list[str]:
    """Get user's followed topics."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT topic FROM followed_topics WHERE telegram_id = ? ORDER BY created_at",
            (telegram_id,)
        )
        rows = await cursor.fetchall()
        return [row[0] for row in rows]

async def mark_news_seen(telegram_id: int, news_url: str):
    """Mark news as seen by user."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO seen_news (telegram_id, news_url) VALUES (?, ?)",
            (telegram_id, news_url)
        )
        await db.commit()

async def is_news_seen(telegram_id: int, news_url: str) -> bool:
    """Check if user has seen this news."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT 1 FROM seen_news WHERE telegram_id = ? AND news_url = ?",
            (telegram_id, news_url)
        )
        return await cursor.fetchone() is not None
```

### Add Memory Commands to Bot
`interfaces/telegram/bot.py` (add handlers):
```python
from memory.user_store import init_db, add_user, follow_topic, unfollow_topic, get_followed_topics

# Initialize DB on startup
async def main():
    logger.info("Initializing database")
    await init_db()
    logger.info("Starting NewsScout Telegram bot")
    await dp.start_polling(bot)

# Add user on /start
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await add_user(message.from_user.id)
    help_text = """NewsScout ready.

Commands:
/follow [topic] - Track topic for notifications
/unfollow [topic] - Stop tracking
/list - Show followed topics
/analyze [topic] - Deep analysis (10-15s)

Or just send a query for quick answer."""
    await message.answer(help_text)

@dp.message(Command("follow"))
async def cmd_follow(message: types.Message):
    topic = message.text.replace("/follow", "").strip()
    if not topic:
        await message.answer("Usage: /follow [topic]\nExample: /follow Python")
        return
    
    success = await follow_topic(message.from_user.id, topic)
    if success:
        await message.answer(f"✅ Now following '{topic}'. You'll get notifications for new articles.")
    else:
        await message.answer(f"Already following '{topic}'.")

@dp.message(Command("unfollow"))
async def cmd_unfollow(message: types.Message):
    topic = message.text.replace("/unfollow", "").strip()
    if not topic:
        await message.answer("Usage: /unfollow [topic]")
        return
    
    success = await unfollow_topic(message.from_user.id, topic)
    if success:
        await message.answer(f"❌ Unfollowed '{topic}'.")
    else:
        await message.answer(f"You weren't following '{topic}'.")

@dp.message(Command("list"))
async def cmd_list(message: types.Message):
    topics = await get_followed_topics(message.from_user.id)
    if not topics:
        await message.answer("Not following any topics yet. Use /follow [topic] to start.")
    else:
        topic_list = "\n".join(f"• {t}" for t in topics)
        await message.answer(f"📋 Following topics:\n{topic_list}")
```

### Add Dependency
```bash
uv add aiosqlite
```

## Validation
```bash
# Start bot
uv run python -m interfaces.telegram.bot

# In Telegram
1. Send: /follow Python
   Expect: "✅ Now following 'Python'..."
2. Send: /follow AI regulation
   Expect: Confirmation
3. Send: /list
   Expect: List with "Python" and "AI regulation"
4. Send: /unfollow Python
   Expect: "❌ Unfollowed..."
5. Send: /list
   Expect: Only "AI regulation"

# Check persistence
6. Stop bot (Ctrl+C)
7. Restart: uv run python -m interfaces.telegram.bot
8. Send: /list
   Expect: "AI regulation" still there (persisted in SQLite)
```

## Clean State
```bash
git add .
git commit -m "feat(telegram): step 05 - local memory with SQLite"
```

## Notes
- Database at `memory/newsscout.db` (gitignored)
- `aiosqlite` for async operations (matches aiogram async pattern)
- `seen_news` table ready for step 06 (notification deduplication)
- Schema uses UNIQUE constraints to prevent duplicates
- Step 06 uses this memory for proactive notifications