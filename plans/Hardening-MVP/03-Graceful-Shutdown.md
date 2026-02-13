# Step 03: Graceful Shutdown

## Goal

Handle SIGTERM/SIGINT signals to cleanly stop scheduler, close DB connections, finish in-flight messages before exit.

**Why Here**: After logging (shutdown events logged), before health check (health check verifies shutdown works).

## Previous Context

Depends on: 02-Logging-Setup (shutdown events logged to file)

**Current State**: Ctrl+C kills process immediately, potential data loss

## Files

- interfaces/telegram/bot.py (modify: add signal handlers to main())

## Pre-Verification
````bash
git log -1  # Expect: commit from Step 02
pytest tests/
# Start bot, verify logs created
python interfaces/telegram/bot.py &
# Note PID, kill gracefully
kill -TERM <PID>
# Expect: immediate exit without cleanup logs
````

## Implementation

**Modify interfaces/telegram/bot.py main()**:
````python
import signal
import asyncio
from contextlib import asynccontextmanager

# Global references for cleanup
_scheduler = None
_bot = None

async def shutdown(sig: signal.Signals):
    """Graceful shutdown handler"""
    logger.info(f"Received signal {sig.name}, shutting down gracefully")
    
    # Stop accepting new jobs
    if _scheduler and _scheduler.running:
        logger.info("Stopping scheduler")
        _scheduler.shutdown(wait=True)  # Finish current jobs
        logger.info("Scheduler stopped")
    
    # Close bot session
    if _bot:
        logger.info("Closing bot session")
        await _bot.session.close()
        logger.info("Bot session closed")
    
    # DB connections auto-close via context managers
    logger.info("Shutdown complete")

async def main():
    global _scheduler, _bot
    
    logger = setup_logging()
    logger.info("NewsScout starting")
    
    # ... existing initialization ...
    
    _bot = bot
    _scheduler = scheduler
    
    # Register signal handlers
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(
            sig,
            lambda s=sig: asyncio.create_task(shutdown(s))
        )
    
    try:
        logger.info("Starting polling")
        await dp.start_polling(bot)
    except asyncio.CancelledError:
        logger.info("Polling cancelled")
    finally:
        await shutdown(signal.SIGTERM)

if __name__ == "__main__":
    try:
        asyncio.run(main())
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(2)
````

## Validation

**Graceful SIGTERM**:
````bash
python interfaces/telegram/bot.py &
BOT_PID=$!
sleep 5
kill -TERM $BOT_PID
# Check logs/newsscout.log
grep "Received signal SIGTERM" logs/newsscout.log
grep "Shutdown complete" logs/newsscout.log
# Expect: both present, clean exit
````

**Graceful SIGINT (Ctrl+C)**:
````bash
python interfaces/telegram/bot.py
# Wait 5 seconds, press Ctrl+C
# Expect: "Received signal SIGINT", "Shutdown complete" in output
````

**No Orphan Processes**:
````bash
ps aux | grep newsscout
# Expect: no zombie processes after shutdown
````

**Tests Pass**:
````bash
pytest tests/
# Expect: 46 passing
````

## Clean State
````bash
git add -A
git commit -m "feat(hardening): add graceful shutdown handlers"
````

## Notes

- Signal handlers must be registered after event loop creation
- `shutdown(wait=True)` ensures scheduler jobs finish (max 30min for notification cycle)
- asyncio.CancelledError expected during shutdown, not an error
- Exit code 0 = clean shutdown, 2 = error during runtime

## Post-Implementation Updates

[Agent fills after completion]

- **`aiogram` Signal Handling**: `dp.start_polling()` has a built-in signal handler that is enabled by default. This conflicts with custom `asyncio` signal handlers. To implement a custom graceful shutdown, it's necessary to call `await dp.start_polling(bot, handle_signals=False)`.
- **`asyncio` Task Cancellation**: A robust shutdown function should not only close resources but also cancel all other running asyncio tasks. This prevents tasks from being stuck in a pending state and ensures the event loop can close cleanly. `asyncio.all_tasks()` is useful for gathering all tasks to be cancelled.
- **Test Patching**: When testing functions that rely on global objects (like the `bot` object in `interfaces/telegram/bot.py`), it's crucial to patch the object in the correct namespace. `mocker.patch("interfaces.telegram.bot.bot")` was used to correctly mock the bot and its methods, resolving a `TelegramBadRequest` error that occurred during testing.