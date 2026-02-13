# Step 02: Logging Setup

## Goal

Replace console logging with rotating file handler. Structured logs to logs/newsscout.log, auto-rotate at 10MB, keep 5 backups.

**Why Here**: After config (uses settings.log_file), before shutdown (shutdown needs to log cleanup).

## Previous Context

Depends on: 01-Config-Management (settings.log_file, settings.log_level)

**Current State**: Logging via print() or basic logger to console

## Files

- shared/logging_config.py (create)
- interfaces/telegram/bot.py (modify: setup logging)
- interfaces/telegram/notifications.py (modify: use logger)
- memory/user_store.py (modify: use logger)
- logs/ (create directory)

## Pre-Verification
````bash
git log -1  # Expect: commit from Step 01
pytest tests/  # Expect: 46 passing
````

## Implementation

**Create logs/ directory**:
````bash
mkdir -p logs
````

**Create shared/logging_config.py**:
````python
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from shared.config import settings

def setup_logging() -> logging.Logger:
    """Configure rotating file logger with structured output"""
    
    # Ensure log directory exists
    settings.log_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Create logger
    logger = logging.getLogger("newsscout")
    logger.setLevel(getattr(logging, settings.log_level.upper()))
    
    # Rotating file handler
    file_handler = RotatingFileHandler(
        settings.log_file,
        maxBytes=settings.log_max_bytes,
        backupCount=settings.log_backup_count
    )
    
    # Structured format
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(module)s:%(funcName)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    
    # Console handler for development
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger
````

**Modify interfaces/telegram/bot.py**:
````python
from shared.logging_config import setup_logging

# Replace existing logger setup
logger = setup_logging()

async def main():
    logger.info("NewsScout starting", extra={
        "db_path": str(settings.db_path),
        "scheduler_interval": settings.scheduler_interval
    })
    # ... rest
````

**Modify interfaces/telegram/notifications.py**:
````python
import logging
logger = logging.getLogger("newsscout")

# Replace print() with logger.info/error/debug
# Example:
async def check_and_notify():
    logger.debug("Starting scheduled news check")
    # ...
    logger.info("Notifications sent", extra={"count": len(notifications)})
````

**Modify memory/user_store.py**:
````python
import logging
logger = logging.getLogger("newsscout")

# Add logging to key operations
async def add_topic(user_id: int, topic: str):
    logger.info("User following topic", extra={"user_id": user_id, "topic": topic})
    # ...
````

## Validation

**Log File Created**:
````bash
ls -lh logs/
# Expect: newsscout.log present
````

**Structured Logs**:
````bash
tail -n 20 logs/newsscout.log
# Expect: timestamp, level, module, message format
````

**Rotation Works**:
````bash
# Generate large log (quick test)
python -c "
import logging
from shared.logging_config import setup_logging
logger = setup_logging()
for i in range(100000):
    logger.info(f'Test log rotation message {i}' * 10)
"
ls -lh logs/
# Expect: newsscout.log.1, newsscout.log.2 etc if >10MB total
````

**Tests Pass**:
````bash
pytest tests/
# Expect: 46 passing
````

## Clean State
````bash
# Clean test logs
rm logs/newsscout.log*
git add -A
git commit -m "feat(hardening): add rotating file logging"
````

## Notes

- Logs directory NOT in .gitignore (want structure tracked, not content)
- Add logs/*.log to .gitignore
- Extra dict enables structured log parsing (grep, log aggregators)
- Console handler kept for development, remove in production

## Post-Implementation Updates

[Agent fills after completion]

- **Root Logger Configuration**: Instead of creating a new "newsscout" logger, the implementation configured the root logger. This is a more robust pattern as it automatically captures logs from all modules (including dependencies like `aiogram` and `apscheduler`) that use the standard `logging.getLogger(__name__)`. This avoids the need to change every `getLogger()` call throughout the app.
- **`extra` Dictionary Keys**: A `KeyError: "Attempt to overwrite 'message' in LogRecord"` was encountered during testing. This was caused by using a reserved keyword (`message`) as a key in the `extra` dictionary for a log call. The fix was to rename the key to something not in the `LogRecord`'s standard attributes (e.g., `error_message`). This is an important convention to follow for structured logging.
- **`.gitignore` for Logs**: The plan was slightly contradictory about gitignoring logs. The final implementation added `/logs/` to `.gitignore` to prevent committing any log files, while the `logs/` directory is created programmatically if it doesn't exist. This keeps the repository clean.