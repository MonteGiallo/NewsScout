"""Entry point del bot Telegram NewsScout.

Configura il Dispatcher aiogram con gli handler dei comandi
e avvia il polling per ricevere messaggi da Telegram.

Handler registrati (in ordine di priorità aiogram):
1. /start → messaggio di benvenuto
2. Qualsiasi testo → Fast Lane (Claude Haiku + Tavily)
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart

from interfaces.telegram.config import TELEGRAM_BOT_TOKEN
from interfaces.telegram.handlers import process_message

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


@dp.message()
async def handle_message(message: types.Message) -> None:
    """Handler catch-all per messaggi di testo.

    Tutto ciò che non è un comando (es. /start) finisce qui.
    Passa il testo al Fast Lane (Claude Haiku) e restituisce la risposta.

    Il filtro message.text esclude messaggi non testuali (foto, sticker, etc.)
    che non sappiamo ancora gestire — restituiamo un messaggio informativo.
    """
    if not message.text:
        await message.answer("I can only process text messages for now.")
        return

    logger.info("Processing query from user %s: %s", message.from_user.id, message.text[:80])

    # Typing indicator: mostra "NewsScout sta scrivendo..." nella chat
    # mentre Claude elabora. Dura ~5 secondi o fino al prossimo messaggio.
    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

    response = await process_message(message.text)
    await message.answer(response)


async def main() -> None:
    """Avvia il bot in modalità polling (per sviluppo locale)."""
    logger.info("Starting NewsScout Telegram bot...")
    # start_polling chiede periodicamente a Telegram se ci sono
    # nuovi messaggi — semplice e adatto allo sviluppo locale.
    # In produzione si usa un webhook (il server riceve push da Telegram).
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
