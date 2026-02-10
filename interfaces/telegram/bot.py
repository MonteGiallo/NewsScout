"""Entry point del bot Telegram NewsScout.

Configura il Dispatcher aiogram con gli handler dei comandi
e avvia il polling per ricevere messaggi da Telegram.

Handler registrati (in ordine di priorità aiogram):
1. /start → messaggio di benvenuto
2. /analyze [topic] → Slow Lane (Claude Sonnet, background task)
3. Qualsiasi testo → Fast Lane (Claude Haiku + Tavily)

L'ordine di registrazione è CRITICO: aiogram controlla gli handler
in sequenza e usa il primo che matcha. Se il catch-all fosse prima
di /analyze, catturerebbe tutto.
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, CommandStart

from interfaces.telegram.config import TELEGRAM_BOT_TOKEN
from interfaces.telegram.handlers import analyze_query, process_message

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
        "NewsScout ready.\n\n"
        "Commands:\n"
        "/analyze [topic] - Deep analysis report (10-15s)\n\n"
        "Or just send a message for a quick answer."
    )


@dp.message(Command("analyze"))
async def cmd_analyze(message: types.Message) -> None:
    """Handler per il comando /analyze — Slow Lane.

    Flusso:
    1. Estrae il topic dal messaggio (es. "/analyze AI regulation" → "AI regulation")
    2. Risponde subito con "Analyzing..." (feedback istantaneo all'utente)
    3. Lancia analyze_query come background task (asyncio.create_task)
    4. Il bot è libero di gestire altri messaggi mentre Sonnet lavora
    5. Quando Sonnet finisce, il report arriva nella chat automaticamente

    asyncio.create_task() è la chiave: dice all'event loop "esegui questa
    coroutine in background, non aspettarmi". Senza di esso, il bot si
    bloccherebbe per 10-15 secondi ad ogni /analyze.
    """
    # Rimuove "/analyze" dal testo e prende il resto come topic
    query = message.text.replace("/analyze", "", 1).strip() if message.text else ""
    if not query:
        await message.answer(
            "Usage: /analyze [topic]\n"
            "Example: /analyze AI regulation"
        )
        return

    logger.info("Analyze request from user %s: %s", message.from_user.id, query)

    # Feedback istantaneo — l'utente sa che il bot sta lavorando
    await message.answer(f"Analyzing '{query}'... This may take 10-15 seconds.")

    # Lancia l'analisi in background. create_task restituisce subito,
    # permettendo al bot di continuare a rispondere ad altri messaggi.
    asyncio.create_task(
        analyze_query(query, message.chat.id, message.bot)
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
