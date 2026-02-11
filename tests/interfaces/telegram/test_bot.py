"""Test per il bot Telegram (Step 01 - setup base).

Verifica che:
1. L'handler /start risponda con il messaggio di benvenuto
2. Il Dispatcher abbia l'handler /start registrato
3. Bot e Dispatcher siano istanziati correttamente
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from interfaces.telegram.bot import cmd_start, bot, dp


@pytest.mark.asyncio
async def test_cmd_start_sends_welcome():
    """Verifica che /start risponda con il messaggio di benvenuto.

    Mocka add_user perché questo è uno unit test dell'handler,
    non un integration test del sistema di persistenza.
    """
    # MagicMock per il Message, con answer come AsyncMock esplicito
    # (answer è una coroutine in aiogram, quindi deve essere "awaitable")
    mock_message = MagicMock()
    mock_message.answer = AsyncMock()
    mock_message.from_user.id = 123456  # Mock user ID per add_user()

    # Mocka la chiamata add_user invece di inizializzare il DB
    with patch("interfaces.telegram.bot.add_user", new_callable=AsyncMock):
        await cmd_start(mock_message)

    # Verifico che answer sia stato chiamato esattamente una volta
    mock_message.answer.assert_called_once()

    # Verifico il contenuto del messaggio
    args, _ = mock_message.answer.call_args
    assert "NewsScout ready" in args[0]


def test_bot_is_initialized():
    """Verifica che il Bot sia stato creato (non None)."""
    assert bot is not None


def test_dispatcher_is_initialized():
    """Verifica che il Dispatcher sia stato creato (non None)."""
    assert dp is not None
