"""Test per la deduplicazione delle notifiche.

Verifica che:
1. Gli articoli già visti non vengono inviati di nuovo
2. Gli articoli nuovi vengono marcati come visti dopo l'invio
"""

import pytest
from unittest.mock import AsyncMock, patch

from interfaces.telegram.notifications import send_notification


@pytest.mark.asyncio
async def test_send_notification_deduplicates():
    """Verifica che is_news_seen previene l'invio di duplicati.

    Scenario: un utente ha già visto un articolo.
    Aspettativa: il messaggio NON viene inviato, mark_news_seen NON viene chiamato.
    """
    bot_mock = AsyncMock()

    # Mock delle funzioni di memoria: simula articolo già visto
    with patch("interfaces.telegram.notifications.is_news_seen", return_value=True):
        with patch("interfaces.telegram.notifications.mark_news_seen") as mark_seen_mock:
            article = {
                "title": "Test Article",
                "url": "http://example.com/test",
                "snippet": "This is a test article"
            }

            await send_notification(bot_mock, 123, "AI", article)

            # Verifica: nessun messaggio inviato
            bot_mock.send_message.assert_not_called()

            # Verifica: non marcato come visto (già lo era)
            mark_seen_mock.assert_not_called()


@pytest.mark.asyncio
async def test_send_notification_marks_seen():
    """Verifica che gli articoli nuovi vengono marcati come visti dopo l'invio.

    Scenario: un utente riceve un articolo nuovo.
    Aspettativa: il messaggio viene inviato, mark_news_seen viene chiamato con i parametri corretti.
    """
    bot_mock = AsyncMock()

    # Mock delle funzioni di memoria: simula articolo NON visto
    with patch("interfaces.telegram.notifications.is_news_seen", return_value=False):
        with patch("interfaces.telegram.notifications.mark_news_seen") as mark_seen_mock:
            article = {
                "title": "New Article",
                "url": "http://example.com/new",
                "snippet": "This is a new article"
            }

            await send_notification(bot_mock, 456, "Python", article)

            # Verifica: messaggio inviato
            bot_mock.send_message.assert_called_once()

            # Verifica: chiamato con telegram_id e URL corretti
            mark_seen_mock.assert_called_once_with(456, "http://example.com/new")


@pytest.mark.asyncio
async def test_send_notification_formats_message():
    """Verifica che il messaggio sia formattato correttamente."""
    bot_mock = AsyncMock()

    with patch("interfaces.telegram.notifications.is_news_seen", return_value=False):
        with patch("interfaces.telegram.notifications.mark_news_seen"):
            article = {
                "title": "Claude 4.6 Released",
                "url": "http://anthropic.com/claude4",
                "snippet": "Anthropic announces Claude 4.6..."
            }

            await send_notification(bot_mock, 789, "AI News", article)

            # Verifica: send_message chiamato con i parametri corretti
            call_args = bot_mock.send_message.call_args
            assert call_args.kwargs["chat_id"] == 789
            assert "AI News" in call_args.kwargs["text"]
            assert "Claude 4.6 Released" in call_args.kwargs["text"]
            assert "http://anthropic.com/claude4" in call_args.kwargs["text"]
            assert call_args.kwargs["parse_mode"] == "Markdown"
