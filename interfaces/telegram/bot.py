"""Entry point del bot Telegram NewsScout.

Configura il Dispatcher aiogram con gli handler dei comandi
e avvia il polling per ricevere messaggi da Telegram.
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart

from interfaces.telegram.config import TELEGRAM_BOT_TOKEN

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot: gestisce la comunicazione HTTP con le API Telegram
# Dispatcher: instrada i messaggi ricevuti verso gli handler corretti
bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: types.Message) -> None:
    """Handler per il comando /start.

    Questo è il primo messaggio che un utente riceve quando
    apre la chat con il bot.
    """
    await message.answer(
        "NewsScout ready. Send a query or /help for commands."
    )


async def main() -> None:
    """Avvia il bot in modalità polling (per sviluppo locale)."""
    logger.info("Starting NewsScout Telegram bot...")
    # start_polling chiede periodicamente a Telegram se ci sono
    # nuovi messaggi — semplice e adatto allo sviluppo locale.
    # In produzione si usa un webhook (il server riceve push da Telegram).
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
