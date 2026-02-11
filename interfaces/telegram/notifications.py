"""Background scheduler per notifiche proattive su news dei topic seguiti.

Questo modulo gestisce:
1. Polling periodico di Tavily per ogni topic seguito
2. Deduplicazione tramite tabella seen_news
3. Invio notifiche Telegram agli utenti interessati

AsyncIOScheduler esegue check_notifications() come background task,
separato dall'event loop del bot (non blocca il polling).
"""

import logging
from pathlib import Path

import aiosqlite
from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from memory.user_store import DB_PATH, get_followed_topics, is_news_seen, mark_news_seen
from tools.tavily_search import search_news

logger = logging.getLogger(__name__)


async def fetch_news_for_topic(topic: str, max_results: int = 5) -> list[dict]:
    """Cerca news per un topic usando Tavily.

    Args:
        topic: Topic da cercare (es. "AI regulation")
        max_results: Numero massimo di risultati (default 5)

    Returns:
        Lista di dict con keys: title, url, content (snippet)
        Restituisce lista vuota in caso di errore (graceful degradation).
    """
    try:
        response = await search_news(topic, max_results=max_results)

        # Tavily restituisce {"results": [...], "query": "..."}
        # Ogni result ha: title, url, content, score
        articles = []
        for result in response.get("results", []):
            articles.append({
                "title": result.get("title", "No title"),
                "url": result.get("url", ""),
                "snippet": result.get("content", "")[:200],  # Limita snippet a 200 char
            })

        logger.debug(f"Tavily search for '{topic}': {len(articles)} articles found")
        return articles

    except Exception as e:
        logger.error(f"Error fetching news for topic '{topic}': {e}")
        return []


async def send_notification(
    bot: Bot,
    telegram_id: int,
    topic: str,
    article: dict
) -> None:
    """Invia notifica Telegram per un singolo articolo.

    Flusso:
    1. Controlla se l'articolo è già stato visto (dedup)
    2. Se nuovo: invia messaggio e marca come visto
    3. Se già visto: skip silenzioso

    Args:
        bot: Istanza Bot di aiogram per inviare messaggi
        telegram_id: ID Telegram del destinatario
        topic: Nome del topic (per contesto nel messaggio)
        article: Dict con keys: title, url, snippet
    """
    url = article.get("url", "")

    # Deduplicazione: se l'utente ha già visto questo URL, skip
    if await is_news_seen(telegram_id, url):
        logger.debug(f"Article already seen by user {telegram_id}: {url[:50]}...")
        return

    # Formatta messaggio con template semplice (no LLM per risparmiare API calls)
    message = (
        f"📰 New on '{topic}':\n\n"
        f"**{article['title']}**\n\n"
        f"{article['snippet']}\n\n"
        f"🔗 {url}"
    )

    try:
        # Invia messaggio Telegram (parse_mode="Markdown" per il bold)
        await bot.send_message(
            chat_id=telegram_id,
            text=message,
            parse_mode="Markdown"
        )

        # Marca come visto per evitare duplicati futuri
        await mark_news_seen(telegram_id, url)

        logger.info(
            f"Notification sent to user {telegram_id} for topic '{topic}': {article['title'][:50]}..."
        )

    except Exception as e:
        logger.error(f"Error sending notification to {telegram_id}: {e}")


async def check_notifications(bot: Bot) -> None:
    """Job dello scheduler: controlla tutti gli utenti e invia notifiche.

    Flusso:
    1. Recupera tutti gli utenti che seguono almeno un topic
    2. Per ogni utente:
       - Recupera la lista dei topic seguiti
       - Per ogni topic:
         - Cerca news su Tavily
         - Invia notifiche per articoli nuovi (con dedup)

    Questa funzione viene eseguita periodicamente da AsyncIOScheduler.
    Gli errori vengono loggati ma non causano il crash dello scheduler.
    """
    try:
        # Query per ottenere tutti i telegram_id univoci che seguono topic
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute(
                "SELECT DISTINCT telegram_id FROM followed_topics"
            )
            users = await cursor.fetchall()

        user_ids = [row[0] for row in users]
        logger.info(f"Checking notifications for {len(user_ids)} users...")

        total_notifications = 0

        # Per ogni utente, cerca news sui topic seguiti
        for telegram_id in user_ids:
            topics = await get_followed_topics(telegram_id)
            logger.debug(f"User {telegram_id} follows {len(topics)} topics")

            for topic in topics:
                articles = await fetch_news_for_topic(topic, max_results=3)

                # Invia notifica per ogni articolo nuovo
                for article in articles:
                    await send_notification(bot, telegram_id, topic, article)
                    total_notifications += 1

        logger.info(
            f"Notification check complete: {len(user_ids)} users, "
            f"{total_notifications} notifications sent"
        )

    except Exception as e:
        logger.error(f"Error in check_notifications: {e}", exc_info=True)


def start_scheduler(bot: Bot) -> AsyncIOScheduler:
    """Avvia lo scheduler per le notifiche periodiche.

    Lo scheduler esegue check_notifications() ogni 30 minuti.
    Il primo check avviene 30 minuti dopo l'avvio del bot.

    Args:
        bot: Istanza Bot da passare al job

    Returns:
        AsyncIOScheduler avviato (può essere fermato con scheduler.shutdown())
    """
    scheduler = AsyncIOScheduler()

    # Job: esegui check_notifications ogni 30 minuti
    # Per test manuali: cambiare a minutes=1, poi ripristinare a 30 prima del commit
    scheduler.add_job(
        check_notifications,
        trigger="interval",
        minutes=30,  # Production interval: Cambia a 1 per test manuali, poi ripristina a 30
        args=[bot],
        id="news_notifications",
        name="Check news for followed topics",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Notification scheduler started (interval: 1 minute FOR TESTING)")

    return scheduler
