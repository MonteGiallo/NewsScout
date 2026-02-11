"""Entry point del bot Telegram NewsScout.

Configura il Dispatcher aiogram con gli handler dei comandi
e avvia il polling per ricevere messaggi da Telegram.

Handler registrati (in ordine di priorità aiogram):
1. /start → messaggio di benvenuto + registrazione utente
2. /follow [topic] → aggiunge topic alla watchlist (SQLite)
3. /unfollow [topic] → rimuove topic dalla watchlist
4. /list → mostra topic seguiti
5. /analyze [topic] → Slow Lane (Claude Sonnet, background task)
6. Qualsiasi testo → Fast Lane (Claude Haiku + Tavily)

L'ordine di registrazione è CRITICO: aiogram controlla gli handler
in sequenza e usa il primo che matcha. Se il catch-all fosse prima
dei comandi, catturerebbe tutto.
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, CommandStart

from interfaces.telegram.config import TELEGRAM_BOT_TOKEN
from interfaces.telegram.handlers import analyze_query, process_message
from interfaces.telegram.notifications import start_scheduler
from memory.user_store import (
    add_user,
    follow_topic,
    get_followed_topics,
    init_db,
    unfollow_topic,
)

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
    apre la chat con il bot. Registra l'utente nel DB se è la prima volta.
    """
    # Registra l'utente nel DB (INSERT OR IGNORE → no errori se già esiste)
    await add_user(message.from_user.id)

    await message.answer(
        "NewsScout ready.\n\n"
        "Commands:\n"
        "/follow [topic] - Track topic for notifications\n"
        "/unfollow [topic] - Stop tracking\n"
        "/list - Show followed topics\n"
        "/analyze [topic] - Deep analysis (10-15s)\n\n"
        "Or send query for quick answer."
    )


@dp.message(Command("follow"))
async def cmd_follow(message: types.Message) -> None:
    """Handler per il comando /follow — aggiunge un topic alla watchlist.

    Flusso:
    1. Estrae il topic dal messaggio (es. "/follow AI" → "AI")
    2. Chiama follow_topic() che tenta l'INSERT nel DB
    3. Restituisce successo o messaggio di duplicato

    Il topic viene salvato esattamente come scritto dall'utente (case-sensitive).
    """
    # Rimuove "/follow" dal testo e prende il resto come topic
    topic = message.text.replace("/follow", "", 1).strip() if message.text else ""
    if not topic:
        await message.answer(
            "Usage: /follow [topic]\n"
            "Example: /follow AI regulation"
        )
        return

    logger.info("Follow request from user %s: %s", message.from_user.id, topic)

    success = await follow_topic(message.from_user.id, topic)
    if success:
        await message.answer(
            f"✅ Now following '{topic}'. You'll get notifications for new articles."
        )
    else:
        await message.answer(f"Already following '{topic}'.")


@dp.message(Command("unfollow"))
async def cmd_unfollow(message: types.Message) -> None:
    """Handler per il comando /unfollow — rimuove un topic dalla watchlist.

    Restituisce successo o messaggio se il topic non era seguito.
    """
    topic = message.text.replace("/unfollow", "", 1).strip() if message.text else ""
    if not topic:
        await message.answer(
            "Usage: /unfollow [topic]\n"
            "Example: /unfollow AI regulation"
        )
        return

    logger.info("Unfollow request from user %s: %s", message.from_user.id, topic)

    success = await unfollow_topic(message.from_user.id, topic)
    if success:
        await message.answer(f"❌ Unfollowed '{topic}'.")
    else:
        await message.answer(f"You were not following '{topic}'.")


@dp.message(Command("list"))
async def cmd_list(message: types.Message) -> None:
    """Handler per il comando /list — mostra tutti i topic seguiti.

    Recupera i topic dal DB e li formatta come bullet list.
    Se non ci sono topic, mostra un messaggio informativo.
    """
    logger.info("List request from user %s", message.from_user.id)

    topics = await get_followed_topics(message.from_user.id)

    if topics:
        # Formatta come bullet list: "📋 Following topics:\n• AI\n• Python"
        topics_list = "\n".join(f"• {topic}" for topic in topics)
        await message.answer(f"📋 Following topics:\n{topics_list}")
    else:
        await message.answer("Not following any topics. Use /follow [topic] to start.")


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

    # Inizializza il DB SQLite prima di accettare messaggi
    # Questo crea le tabelle se non esistono (idempotente)
    await init_db()
    logger.info("Database initialized")

    # Avvia lo scheduler per le notifiche proattive
    # AsyncIOScheduler esegue in background, non blocca il polling
    scheduler = start_scheduler(bot)
    logger.info("Starting bot with notification scheduler")

    # start_polling chiede periodicamente a Telegram se ci sono
    # nuovi messaggi — semplice e adatto allo sviluppo locale.
    # In produzione si usa un webhook (il server riceve push da Telegram).
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
