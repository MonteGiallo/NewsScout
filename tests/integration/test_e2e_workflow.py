"""Test end-to-end per validare il workflow completo Telegram Intelligence.

Questi test validano il flusso completo:
1. User follows topic → salvataggio DB
2. Notification scheduler → fetch Tavily → send message
3. Deduplication → secondo check non invia duplicati
4. Unfollow → stop notifiche
5. Persistence → dati sopravvivono al restart

Ogni test usa fixture isolate (DB temporaneo, mock Tavily, mock Bot)
per garantire riproducibilità senza side effects.
"""

import pytest

from memory.user_store import (
    add_user,
    follow_topic,
    get_followed_topics,
    unfollow_topic,
    mark_news_seen,
    is_news_seen,
)
from interfaces.telegram.notifications import check_notifications


@pytest.mark.asyncio
async def test_follow_notify_deduplicate_cycle(test_db, mock_bot, mock_tavily_search):
    """Test ciclo completo: follow → notifica → dedup → no duplicati.

    Scenario:
    1. User segue "Python"
    2. Scheduler fa check → trova 2 articoli (mock) → invia 2 notifiche
    3. Secondo check (simula 30min dopo) → 0 notifiche (dedup funziona)

    Verifica:
    - Topic salvato in DB
    - Notifiche inviate al telegram_id corretto
    - Contenuto messaggio include title articolo
    - Secondo check non invia duplicati
    """
    user_id = 123456

    # Registra utente nel DB (prerequisito per follow_topic)
    await add_user(user_id)

    # User segue topic via /follow command
    result = await follow_topic(user_id, "Python")
    assert result is True, "follow_topic should return True for new topic"

    # Verifica topic salvato in DB
    topics = await get_followed_topics(user_id)
    assert "Python" in topics, "Topic should be persisted in database"

    # Trigger notification check (simula scheduler job)
    await check_notifications(mock_bot)

    # Verifica notifiche inviate
    # Mock restituisce 2 articoli → mi aspetto 2 chiamate a send_message
    assert mock_bot.send_message.call_count == 2, "Should send 2 notifications (one per article)"

    # Verifica primo messaggio inviato al telegram_id corretto
    first_call = mock_bot.send_message.call_args_list[0]
    assert first_call.kwargs["chat_id"] == user_id, "Message should be sent to correct user"

    # Verifica contenuto messaggio include title articolo
    first_message = first_call.kwargs["text"]
    assert "Python 3.13" in first_message, "Message should contain article title"

    # Secondo check notifiche (simula 30 minuti dopo)
    mock_bot.reset_mock()  # Reset call counter
    await check_notifications(mock_bot)

    # Verifica NO duplicati inviati (deduplicazione funziona)
    assert mock_bot.send_message.call_count == 0, "Deduplication should prevent duplicate notifications"


@pytest.mark.asyncio
async def test_multiple_users_different_topics(test_db, mock_bot, mock_tavily_search):
    """Test notifiche targeting corretto per più utenti con topic diversi.

    Scenario:
    - User A segue "Python"
    - User B segue "AI Regulation"
    - Check notifications → entrambi ricevono notifiche

    Verifica:
    - Entrambi gli user_id ricevono messaggi
    - Messaggi contengono content topic-specific (Python vs AI)
    """
    user_a = 111111
    user_b = 222222

    # Registra entrambi gli utenti nel DB
    await add_user(user_a)
    await add_user(user_b)

    # Due utenti seguono topic diversi
    await follow_topic(user_a, "Python")
    await follow_topic(user_b, "AI Regulation")

    # Trigger notification check
    await check_notifications(mock_bot)

    # Verifica entrambi ricevono notifiche
    # 2 articoli per user_a + 2 per user_b = 4 chiamate totali
    assert mock_bot.send_message.call_count == 4, "Both users should receive notifications"

    # Estrai telegram_id di ogni chiamata
    calls = mock_bot.send_message.call_args_list
    user_ids = [call.kwargs["chat_id"] for call in calls]

    assert user_a in user_ids, "User A should receive notifications"
    assert user_b in user_ids, "User B should receive notifications"

    # Verifica topic-specific content (entrambi i topic appaiono nei messaggi)
    # Nota: il mock Tavily restituisce sempre gli stessi 2 articoli,
    # ma i messaggi includono il topic nel prefix "📰 New on '{topic}'"
    messages = [call.kwargs["text"] for call in calls]

    # Verifica che i messaggi contengano i topic seguiti
    python_messages = [msg for msg in messages if "Python" in msg]
    ai_messages = [msg for msg in messages if "AI Regulation" in msg]

    assert len(python_messages) > 0, "Should have messages for Python topic"
    assert len(ai_messages) > 0, "Should have messages for AI Regulation topic"


@pytest.mark.asyncio
async def test_unfollow_stops_notifications(test_db, mock_bot, mock_tavily_search):
    """Test unfollow rimuove utente dal notification loop.

    Scenario:
    1. User segue "Python" → riceve notifiche
    2. User fa /unfollow Python
    3. Nuovo check → NO notifiche inviate

    Verifica:
    - Prima del unfollow: notifiche arrivano
    - Dopo unfollow: notifiche stoppate
    """
    user_id = 123456

    # Registra utente nel DB
    await add_user(user_id)

    # User segue topic e riceve prima notifica
    await follow_topic(user_id, "Python")
    await check_notifications(mock_bot)

    initial_count = mock_bot.send_message.call_count
    assert initial_count > 0, "Should receive notifications before unfollow"

    # User fa unfollow
    result = await unfollow_topic(user_id, "Python")
    assert result is True, "unfollow_topic should return True"

    # Nuovo check notifiche (dopo unfollow)
    mock_bot.reset_mock()
    await check_notifications(mock_bot)

    # Verifica NO notifiche inviate
    assert mock_bot.send_message.call_count == 0, "No notifications after unfollow"


@pytest.mark.asyncio
async def test_memory_persists_across_restarts(test_db):
    """Test persistence: followed topics e seen news sopravvivono al restart.

    Scenario:
    1. User segue topic + marca news visto
    2. Simula restart (nuova query DB)
    3. Verifica dati ancora presenti

    Verifica:
    - Topic seguito persiste
    - News marcato come visto persiste
    - No side effects da altre operazioni
    """
    user_id = 123456
    topic = "Python"
    url = "https://example.com/article"

    # Registra utente nel DB
    await add_user(user_id)

    # Initial state: follow + mark seen
    await follow_topic(user_id, topic)
    await mark_news_seen(user_id, url)

    # Simula restart: nuova connessione DB (fixture test_db è ancora attiva)
    # Le funzioni get_* aprono nuova connessione ogni volta → simula restart
    topics = await get_followed_topics(user_id)
    assert topic in topics, "Followed topic should persist across restart"

    seen = await is_news_seen(user_id, url)
    assert seen is True, "Seen news should persist across restart"

    # Verifica deduplicazione funziona anche dopo restart
    # (mark_news_seen è idempotente, può essere chiamato più volte)
    await mark_news_seen(user_id, url)
    seen_again = await is_news_seen(user_id, url)
    assert seen_again is True, "Deduplication should work after multiple mark_seen calls"
