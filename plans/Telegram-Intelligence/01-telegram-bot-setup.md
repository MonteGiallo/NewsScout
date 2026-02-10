# Step 01: Telegram Bot Setup

## Goal
Create minimal Telegram bot infrastructure with aiogram, environment configuration, and health check endpoint. Validates bot token and establishes foundation for agent integration.

## Previous Context
None (first step).

## Files
- `.env` (create): Telegram bot token
- `interfaces/telegram/__init__.py` (create)
- `interfaces/telegram/bot.py` (create): Main bot entry point
- `interfaces/telegram/config.py` (create): Environment variables loader
- `tests/interfaces/telegram/test_bot.py` (create): Basic bot tests

## Pre-Verification
```bash
pwd  # Expect: ~/projects/NewsScout
git status  # Expect: on main, clean
uv run pytest  # Expect: existing tests pass
```

## Implementation

### Create Telegram Bot Token
1. Open Telegram, search `@BotFather`
2. Send `/newbot`, follow prompts
3. Copy token (format: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

### Add to Environment
Create `.env`:
```env
TELEGRAM_BOT_TOKEN=your_token_here
```

Add to `.gitignore` (if not present):
```
.env
```

### Create Bot Infrastructure
`interfaces/telegram/__init__.py`:
```python
"""Telegram bot interface for NewsScout."""
```

`interfaces/telegram/config.py`:
```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN not found in environment")
```

`interfaces/telegram/bot.py`:
```python
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from interfaces.telegram.config import TELEGRAM_BOT_TOKEN

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer("NewsScout ready. Send a query or /help for commands.")

async def main():
    logger.info("Starting NewsScout Telegram bot")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
```

### Add Dependencies
```bash
uv add aiogram python-dotenv
```

## Validation
```bash
# Run bot (keep terminal open)
uv run python -m interfaces.telegram.bot

# In Telegram app
1. Search for your bot (@YourBotName)
2. Send /start
3. Expect: "NewsScout ready. Send a query or /help for commands."
4. Ctrl+C to stop bot
```

## Clean State
```bash
git add .
git commit -m "feat(telegram): step 01 - bot setup with aiogram"
```

## Notes
- Using polling (not webhook) for local dev simplicity
- Webhook migration in deployment phase (not now)
- Bot token lives in `.env`, never committed
- Step 02 adds actual command handlers