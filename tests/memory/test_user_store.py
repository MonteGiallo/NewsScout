"""Smoke tests per il modulo memory.user_store.

Questi test verificano il ciclo base di operazioni CRUD:
- Seguire un topic
- Listare topic seguiti
- Smettere di seguire un topic
- Gestione duplicati

Usano un DB temporaneo (tmp_path fixture di pytest) per non
interferire con il DB di produzione in memory/newsscout.db.
"""

import pytest
import pytest_asyncio

import memory.user_store as store
from memory.user_store import (
    follow_topic,
    get_followed_topics,
    init_db,
    is_news_seen,
    mark_news_seen,
    unfollow_topic,
)


@pytest_asyncio.fixture
async def test_db(tmp_path):
    """Override DB_PATH con un file temporaneo.

    Questo fixture è async perché init_db() è async.
    Salva il DB_PATH originale, lo sostituisce con un temp file,
    inizializza lo schema, e poi ripristina il path originale
    alla fine del test (cleanup automatico).
    """
    original_path = store.DB_PATH
    store.DB_PATH = tmp_path / "test.db"
    await init_db()
    yield store.DB_PATH
    store.DB_PATH = original_path  # Ripristina per non interferire con altri test


@pytest.mark.asyncio
async def test_follow_unfollow_cycle(test_db):
    """Verifica il workflow base: follow → list → unfollow.

    Questo è un "smoke test" — testa il percorso felice senza
    edge cases. Se questo test passa, sappiamo che le operazioni
    base funzionano.
    """
    user_id = 123456

    # Follow topic
    result = await follow_topic(user_id, "AI")
    assert result is True, "Primo follow dovrebbe avere successo"

    # Verifica che sia nella lista
    topics = await get_followed_topics(user_id)
    assert "AI" in topics, "Topic dovrebbe essere nella lista"

    # Tentativo di follow duplicato (dovrebbe fallire)
    result = await follow_topic(user_id, "AI")
    assert result is False, "Follow duplicato dovrebbe restituire False"

    # Unfollow
    result = await unfollow_topic(user_id, "AI")
    assert result is True, "Unfollow dovrebbe avere successo"

    # Verifica rimozione
    topics = await get_followed_topics(user_id)
    assert "AI" not in topics, "Topic non dovrebbe più essere nella lista"


@pytest.mark.asyncio
async def test_multiple_topics(test_db):
    """Verifica che un utente possa seguire più topic contemporaneamente."""
    user_id = 789012

    # Segue 3 topic diversi
    await follow_topic(user_id, "Python")
    await follow_topic(user_id, "AI regulation")
    await follow_topic(user_id, "Climate change")

    topics = await get_followed_topics(user_id)
    assert len(topics) == 3, "Dovrebbero esserci 3 topic"
    assert "Python" in topics
    assert "AI regulation" in topics
    assert "Climate change" in topics


@pytest.mark.asyncio
async def test_unfollow_nonexistent(test_db):
    """Verifica che unfollow di un topic mai seguito restituisca False."""
    user_id = 345678

    result = await unfollow_topic(user_id, "NonExistent")
    assert result is False, "Unfollow di topic mai seguito dovrebbe restituire False"


@pytest.mark.asyncio
async def test_news_deduplication(test_db):
    """Verifica il sistema di deduplicazione news (per Step 06).

    Anche se mark_news_seen e is_news_seen non sono ancora usati
    dal bot, li testiamo ora per preparare Step 06 (notifiche proattive).
    """
    user_id = 111222
    news_url = "https://example.com/article-123"

    # Prima volta: news non vista
    seen = await is_news_seen(user_id, news_url)
    assert seen is False, "News non dovrebbe essere vista inizialmente"

    # Marca come vista
    await mark_news_seen(user_id, news_url)

    # Seconda volta: news vista
    seen = await is_news_seen(user_id, news_url)
    assert seen is True, "News dovrebbe essere vista dopo mark_news_seen"

    # Tentativo di marcare di nuovo (INSERT OR IGNORE → no errori)
    await mark_news_seen(user_id, news_url)  # Non dovrebbe crashare
