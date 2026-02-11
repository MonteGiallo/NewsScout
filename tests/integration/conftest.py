"""Fixtures condivisi per i test di integrazione end-to-end.

Questo modulo fornisce:
- test_db: Database SQLite temporaneo isolato
- mock_bot: Bot Telegram mockato per tracciare invii
- mock_tavily_search: Mock delle risposte Tavily per evitare API calls reali
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock
from pathlib import Path


@pytest_asyncio.fixture
async def test_db(tmp_path):
    """Database temporaneo per test di integrazione.

    Sostituisce temporaneamente memory.user_store.DB_PATH con un path
    in tmp_path, inizializza il DB pulito, poi ripristina il path originale.

    IMPORTANTE: Anche notifications.py importa DB_PATH, quindi devo
    patchare ENTRAMBI i moduli (problema del "from X import Y" in Python
    che crea una copia locale del riferimento).

    Ogni test ottiene un DB isolato → no contaminazione tra test.
    """
    import memory.user_store as store
    import interfaces.telegram.notifications as notifications

    # Salva path originale per ripristinarlo dopo
    original_store_path = store.DB_PATH
    original_notifications_path = notifications.DB_PATH

    # Usa DB temporaneo in tmp_path (pytest lo pulisce automaticamente)
    test_db_path = tmp_path / "test_integration.db"
    store.DB_PATH = test_db_path
    notifications.DB_PATH = test_db_path  # Patch anche il modulo notifications!

    # Inizializza schema SQLite (crea tabelle)
    await store.init_db()

    # Yield: il test può ora usare il DB pulito
    yield test_db_path

    # Teardown: ripristina path originale per non contaminare altri test
    store.DB_PATH = original_store_path
    notifications.DB_PATH = original_notifications_path


@pytest.fixture
def mock_bot():
    """Mock di aiogram Bot con send_message tracciabile.

    Ogni chiamata a bot.send_message() viene registrata in call_args_list,
    permettendo ai test di verificare:
    - Quante notifiche sono state inviate
    - A quali user_id
    - Con quale contenuto

    Returns:
        AsyncMock con send_message configurato come coroutine
    """
    bot = AsyncMock()
    bot.send_message = AsyncMock()
    return bot


@pytest.fixture
def mock_tavily_search(mocker):
    """Mock delle risposte Tavily per evitare API calls reali.

    Mocka interfaces.telegram.notifications.search_news (che è importato
    da tools.tavily_search) con risultati hardcoded.

    Restituisce 2 articoli fake per ogni query, simulando una risposta
    Tavily standard con title, url, content (snippet).

    Args:
        mocker: pytest-mock fixture

    Returns:
        AsyncMock con return_value configurato
    """
    # Patch la funzione nel modulo dove viene USATA, non dove è definita
    # (notifications.py fa: from tools.tavily_search import search_news)
    # IMPORTANTE: usa AsyncMock perché search_news è una coroutine
    mock_search = mocker.patch(
        "interfaces.telegram.notifications.search_news",
        new_callable=AsyncMock
    )

    # Simula risposta Tavily standard: {"results": [...]}
    mock_search.return_value = {
        "results": [
            {
                "title": "Python 3.13 Released",
                "url": "https://python.org/news/3.13",
                "content": "New features include performance improvements and better error messages...",
                "score": 0.95,
            },
            {
                "title": "AI Regulation Updates",
                "url": "https://news.example.com/ai-reg",
                "content": "EU announces new guidelines for AI development and deployment...",
                "score": 0.88,
            },
        ],
        "query": "Python",  # Il topic viene ignorato nel mock
    }

    return mock_search
