import asyncio
import logging
import sys
import signal
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, CommandStart

from shared.config import settings, validate_adapter_config
from shared.logging_config import setup_logging
from shared.backup import run_backup_task
from shared.health_server import HealthServer
from interfaces.telegram.handlers import analyze_query, process_message
from interfaces.telegram.notifications import start_scheduler
from memory.user_store import (
    add_user,
    follow_topic,
    get_followed_topics,
    init_db,
    unfollow_topic,
)

# Setup logging first
setup_logging()
logger = logging.getLogger(__name__)


async def shutdown(
    sig: signal.Signals,
    bot: Bot,
    scheduler: AsyncIOScheduler,
    health_server: HealthServer | None = None,
):
    """Graceful shutdown. Order matters:
    1. Stop scheduler (wait for running jobs to finish)
    2. Close bot session (stop accepting updates)
    3. Cancel remaining async tasks
    4. Stop health server LAST (so monitoring sees us shutting down)
    """
    logger.warning(f"Received stop signal {sig.name}, shutting down...")

    # 1. Stop scheduler
    if scheduler and scheduler.running:
        logger.info("Stopping scheduler, waiting for current jobs to finish...")
        scheduler.shutdown(wait=True)
        logger.info("Scheduler stopped.")

    # 2. Close bot session
    logger.info("Closing bot session...")
    await bot.session.close()
    logger.info("Bot session closed.")

    # 3. Cancel remaining tasks
    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)

    # 4. Health server last — monitoring can observe shutdown in progress
    if health_server:
        await health_server.stop()

    logger.info("Shutdown complete.")


async def cmd_start(message: types.Message) -> None:
    """Handler per il comando /start."""
    await add_user(message.from_user.id)
    await message.answer(
        "*Welcome to NewsScout* 🔍\n\n"
        "Your AI-powered news assistant. Ask me anything or use a command:\n\n"
        "/follow [topic] — get notified when there's news on a topic\n"
        "/unfollow [topic] — stop tracking a topic\n"
        "/list — see what you're following\n"
        "/analyze [topic] — deep analysis with sources (10-15s)\n\n"
        "Or just ask: _\"What's happening with electric vehicles?\"_"
    )


async def cmd_follow(message: types.Message) -> None:
    """Handler per il comando /follow — aggiunge un topic alla watchlist."""
    topic = message.text.replace("/follow", "", 1).strip() if message.text else ""
    if not topic:
        await message.answer("Usage: /follow [topic]\nExample: /follow AI regulation")
        return

    logger.info(f"Follow request from user {message.from_user.id}: {topic}")
    success = await follow_topic(message.from_user.id, topic)
    if success:
        await message.answer(f"✅ Now following '{topic}'. You'll get notifications.")
    else:
        await message.answer(f"Already following '{topic}'.")


async def cmd_unfollow(message: types.Message) -> None:
    """Handler per il comando /unfollow — rimuove un topic."""
    topic = message.text.replace("/unfollow", "", 1).strip() if message.text else ""
    if not topic:
        await message.answer("Usage: /unfollow [topic]\nExample: /unfollow AI regulation")
        return

    logger.info(f"Unfollow request from user {message.from_user.id}: {topic}")
    success = await unfollow_topic(message.from_user.id, topic)
    if success:
        await message.answer(f"❌ Unfollowed '{topic}'.")
    else:
        await message.answer(f"You were not following '{topic}'.")


async def cmd_list(message: types.Message) -> None:
    """Handler per il comando /list — mostra i topic seguiti."""
    logger.info(f"List request from user {message.from_user.id}")
    topics = await get_followed_topics(message.from_user.id)
    if topics:
        topics_list = "\n".join(f"• {topic}" for topic in topics)
        await message.answer(f"📋 Following topics:\n{topics_list}")
    else:
        await message.answer("Not following any topics. Use /follow to start.")


async def cmd_analyze(message: types.Message, bot: Bot) -> None:
    """Handler per il comando /analyze — Slow Lane."""
    query = message.text.replace("/analyze", "", 1).strip() if message.text else ""
    if not query:
        await message.answer("Usage: /analyze [topic]\nExample: /analyze AI regulation")
        return

    logger.info(f"Analyze request from user {message.from_user.id}: {query}")
    await message.answer(f"Analyzing '{query}'... This may take 10-15 seconds.")
    asyncio.create_task(analyze_query(query, message.chat.id, bot=bot))


async def handle_message(message: types.Message) -> None:
    """Handler catch-all per messaggi di testo."""
    if not message.text:
        await message.answer("I can only process text messages for now.")
        return

    logger.info(f"Processing query from user {message.from_user.id}: {message.text[:80]}")
    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    response = await process_message(message.text)
    await message.answer(response)


def register_handlers(dp: Dispatcher):
    """Registered handlers to the dispatcher"""
    dp.message.register(cmd_start, CommandStart())
    dp.message.register(cmd_follow, Command("follow"))
    dp.message.register(cmd_unfollow, Command("unfollow"))
    dp.message.register(cmd_list, Command("list"))
    dp.message.register(cmd_analyze, Command("analyze"))
    dp.message.register(handle_message)


async def main() -> None:
    """Avvia il bot e gestisce il ciclo di vita dell'applicazione."""
    try:
        validate_adapter_config("telegram")
        logger.info(
            "Config loaded",
            extra={"db_path": settings.db_path, "scheduler": f"{settings.scheduler_interval}s"}
        )
    except ValueError as e:
        logger.error(f"Config validation failed: {e}")
        sys.exit(1)
        
    # Bot: gestisce la comunicazione HTTP con le API Telegram
    # Dispatcher: instrada i messaggi ricevuti verso gli handler corretti
    bot = Bot(token=settings.telegram_bot_token)
    dp = Dispatcher()
    
    dp["bot"] = bot

    # Initialize DB
    await init_db()
    
    register_handlers(dp)

    # Start notification scheduler
    scheduler = start_scheduler(bot)
    logger.info("Started bot with notification scheduler")

    # Add daily backup job
    scheduler.add_job(
        run_backup_task,
        trigger="cron",
        hour=3,
        minute=0,
        id="daily_backup",
        name="Daily database backup",
        replace_existing=True,
    )
    logger.info("Scheduled daily backup job.")

    # Avvia health server PRIMA del polling
    health_server = HealthServer(scheduler, bot)
    await health_server.start()

    # Register signal handlers for graceful shutdown
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(
            sig,
            lambda s=sig: asyncio.create_task(
                shutdown(s, bot, scheduler, health_server)
            ),
        )

    try:
        logger.info("Starting NewsScout Telegram bot polling...")
        await dp.start_polling(bot, handle_signals=False)
    except asyncio.CancelledError:
        logger.info("Polling was cancelled, which is expected on shutdown.")
    finally:
        await shutdown(signal.SIGTERM, bot, scheduler, health_server)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit, asyncio.CancelledError):
        logger.info("Bot stopped.")
    except Exception as e:
        logger.critical("Bot failed catastrophically", exc_info=e)
        sys.exit(2)

