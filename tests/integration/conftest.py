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
async def test_db(tmp_path, monkeypatch):
    """Database temporaneo per test di integrazione.

    Usa monkeypatch per sovrascrivere settings.db_path con un DB temporaneo
    per la durata del test. Questo garantisce l'isolamento senza dover
    patchare manualmente moduli multipli.
    """
    from shared.config import settings
    from memory.user_store import init_db

    test_db_path = tmp_path / "test_integration.db"
    monkeypatch.setattr(settings, "db_path", test_db_path)

    # Inizializza schema SQLite (crea tabelle)
    await init_db()

    # Yield: il test può ora usare il DB pulito
    yield test_db_path

    # monkeypatch fa il teardown automaticamente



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
