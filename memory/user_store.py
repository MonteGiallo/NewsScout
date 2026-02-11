"""SQLite user store per gestire followed topics e seen news.

Questo modulo fornisce operazioni CRUD async per:
- Registrare nuovi utenti
- Tracciare topic seguiti (per notifiche proattive)
- Marcare news già viste (deduplicazione)

Tutte le funzioni sono async e usano aiosqlite per non bloccare
l'event loop di aiogram. Type hints obbligatori per mypy.
"""

import logging
from pathlib import Path

import aiosqlite

logger = logging.getLogger(__name__)

# Il DB file vive nella stessa directory del modulo
# Sarà creato automaticamente da init_db() al primo avvio
DB_PATH = Path(__file__).parent / "newsscout.db"


async def init_db() -> None:
    """Inizializza il database eseguendo schema.sql.

    Questa funzione è idempotente: può essere chiamata più volte
    senza effetti collaterali (le tabelle usano IF NOT EXISTS).
    """
    schema_path = Path(__file__).parent / "schema.sql"
    schema_sql = schema_path.read_text()

    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(schema_sql)
        await db.commit()

    logger.info(f"Database initialized at {DB_PATH}")


async def add_user(telegram_id: int) -> None:
    """Registra un nuovo utente (INSERT OR IGNORE).

    OR IGNORE significa: se l'utente esiste già, non fare nulla.
    Questo previene errori quando l'utente fa /start più volte.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT OR IGNORE INTO users (telegram_id) VALUES (?)",
            (telegram_id,)
        )
        if cursor.rowcount > 0:
            logger.info(f"New user registered: {telegram_id}")
        await db.commit()


async def follow_topic(telegram_id: int, topic: str) -> bool:
    """Aggiunge un topic alla lista followed dell'utente.

    Args:
        telegram_id: ID Telegram dell'utente
        topic: Nome del topic da seguire

    Returns:
        True se il topic è stato aggiunto, False se già seguito

    Nota: Cattura IntegrityError per gestire duplicati senza crashare.
    Questo è l'UNICO caso in cui catturiamo un'eccezione invece di
    lasciarla propagare (fail fast pattern).
    """
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO followed_topics (telegram_id, topic) VALUES (?, ?)",
                (telegram_id, topic)
            )
            await db.commit()
        logger.info(f"User {telegram_id} now follows '{topic}'")
        return True
    except aiosqlite.IntegrityError:
        # UNIQUE constraint fallita → topic già seguito
        logger.debug(f"User {telegram_id} already follows '{topic}'")
        return False


async def unfollow_topic(telegram_id: int, topic: str) -> bool:
    """Rimuove un topic dalla lista followed dell'utente.

    Args:
        telegram_id: ID Telegram dell'utente
        topic: Nome del topic da smettere di seguire

    Returns:
        True se il topic è stato rimosso, False se non era seguito
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM followed_topics WHERE telegram_id = ? AND topic = ?",
            (telegram_id, topic)
        )
        await db.commit()

        if cursor.rowcount > 0:
            logger.info(f"User {telegram_id} unfollowed '{topic}'")
            return True
        else:
            logger.debug(f"User {telegram_id} was not following '{topic}'")
            return False


async def get_followed_topics(telegram_id: int) -> list[str]:
    """Recupera tutti i topic seguiti da un utente.

    Args:
        telegram_id: ID Telegram dell'utente

    Returns:
        Lista di topic (ordinati per data di creazione, più recenti ultimi)
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT topic FROM followed_topics WHERE telegram_id = ? ORDER BY created_at",
            (telegram_id,)
        )
        rows = await cursor.fetchall()

    topics = [row[0] for row in rows]
    logger.debug(f"User {telegram_id} follows {len(topics)} topics")
    return topics


async def mark_news_seen(telegram_id: int, news_url: str) -> None:
    """Marca una news come già vista dall'utente.

    Usata dallo Step 06 (notifiche proattive) per evitare di inviare
    lo stesso articolo più volte.

    Args:
        telegram_id: ID Telegram dell'utente
        news_url: URL dell'articolo visto
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO seen_news (telegram_id, news_url) VALUES (?, ?)",
            (telegram_id, news_url)
        )
        await db.commit()

    logger.debug(f"Marked news as seen for user {telegram_id}: {news_url[:50]}...")


async def is_news_seen(telegram_id: int, news_url: str) -> bool:
    """Controlla se una news è già stata vista dall'utente.

    Usata dallo Step 06 per filtrare news duplicate prima di inviarle.

    Args:
        telegram_id: ID Telegram dell'utente
        news_url: URL dell'articolo da controllare

    Returns:
        True se l'utente ha già visto questa news, False altrimenti
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT 1 FROM seen_news WHERE telegram_id = ? AND news_url = ? LIMIT 1",
            (telegram_id, news_url)
        )
        row = await cursor.fetchone()

    return row is not None
