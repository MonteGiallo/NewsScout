"""Test per handlers.py e bot.py — Step 03 + 04.

Verifica che:
1. Claude risponda direttamente per domande generali (end_turn, no tool)
2. Claude chiami search_news per news recenti, poi sintetizzi (tool_use → end_turn)
3. Errori vengano gestiti con messaggio user-friendly (no crash)
4. execute_tool rifiuti tool sconosciuti
5. handle_message (Fast Lane) passi correttamente a process_message
6. /analyze (Slow Lane) lanci background task con analyze_query

Strategia di mock:
- Il client AsyncAnthropic è mockato con patch() sul modulo handlers
- messages.create è un AsyncMock (perché è una coroutine)
- Le risposte simulano il formato reale dell'SDK Anthropic (content blocks)
"""

import json

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import interfaces.telegram.handlers as handlers_module
from interfaces.telegram.handlers import process_message
from agent.tools_registry import execute_tool


# --- Helper per costruire risposte mock ---
# Replicano la struttura degli oggetti restituiti dall'SDK Anthropic

def _make_text_response(text: str) -> MagicMock:
    """Crea una risposta end_turn con testo (Claude risponde senza tool)."""
    text_block = MagicMock()
    text_block.text = text
    text_block.type = "text"

    response = MagicMock()
    response.stop_reason = "end_turn"
    response.content = [text_block]
    return response


def _make_tool_use_response(
    tool_name: str, tool_input: dict, tool_id: str = "toolu_test123"
) -> MagicMock:
    """Crea una risposta tool_use (Claude vuole chiamare un tool)."""
    tool_block = MagicMock()
    tool_block.type = "tool_use"
    tool_block.name = tool_name
    tool_block.input = tool_input
    tool_block.id = tool_id

    response = MagicMock()
    response.stop_reason = "tool_use"
    # content può avere sia testo che tool_use; qui mettiamo solo tool_use
    response.content = [tool_block]
    return response


# --- Test process_message ---

@pytest.mark.asyncio
async def test_direct_response_no_tool():
    """Claude risponde direttamente senza usare tool (domanda generale)."""
    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(
        return_value=_make_text_response("Python is a programming language.")
    )

    with patch.object(handlers_module, "client", mock_client):
        result = await process_message("What is Python?")

    assert result == "Python is a programming language."
    # Verifico che Claude sia stato chiamato esattamente una volta (no loop)
    mock_client.messages.create.assert_called_once()


@pytest.mark.asyncio
async def test_tool_call_then_response():
    """Claude chiama search_news, riceve risultati, poi sintetizza."""
    mock_client = MagicMock()

    # Prima chiamata: Claude chiede di usare search_news
    tool_response = _make_tool_use_response(
        tool_name="search_news",
        tool_input={"query": "Python 3.13 release"},
    )
    # Seconda chiamata: Claude sintetizza i risultati
    final_response = _make_text_response("Python 3.13 was released with new features.")

    # side_effect fa sì che la prima chiamata restituisca tool_response,
    # la seconda restituisca final_response (simula 2 iterazioni del loop)
    mock_client.messages.create = AsyncMock(
        side_effect=[tool_response, final_response]
    )

    # Mock anche execute_tool per non chiamare Tavily
    fake_tavily_result = json.dumps({
        "results": [{"title": "Python 3.13 Released", "url": "https://example.com"}],
        "query": "Python 3.13 release",
    })

    with patch.object(handlers_module, "client", mock_client), \
         patch("interfaces.telegram.handlers.execute_tool", new_callable=AsyncMock, return_value=fake_tavily_result):
        result = await process_message("Latest news on Python 3.13")

    assert "Python 3.13" in result
    # Due chiamate a Claude: una con la query, una con i risultati del tool
    assert mock_client.messages.create.call_count == 2


@pytest.mark.asyncio
async def test_error_returns_friendly_message():
    """Se Claude o il tool falliscono, l'utente riceve un messaggio amichevole."""
    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(
        side_effect=Exception("API connection error")
    )

    with patch.object(handlers_module, "client", mock_client):
        result = await process_message("any query")

    # Non deve crashare — deve restituire il messaggio di fallback
    assert "sorry" in result.lower()
    assert "wrong" in result.lower()


@pytest.mark.asyncio
async def test_max_iterations_returns_fallback():
    """Se Claude continua a chiamare tool senza mai terminare, il loop esce."""
    mock_client = MagicMock()

    # Ogni chiamata restituisce un tool_use → loop infinito (frenato da MAX_ITERATIONS)
    infinite_tool = _make_tool_use_response(
        tool_name="search_news",
        tool_input={"query": "infinite loop"},
    )
    mock_client.messages.create = AsyncMock(return_value=infinite_tool)

    fake_result = json.dumps({"results": [], "query": "infinite loop"})

    with patch.object(handlers_module, "client", mock_client), \
         patch("interfaces.telegram.handlers.execute_tool", new_callable=AsyncMock, return_value=fake_result):
        result = await process_message("trigger infinite loop")

    assert "too many steps" in result.lower()
    # Deve aver chiamato Claude esattamente MAX_ITERATIONS volte
    assert mock_client.messages.create.call_count == handlers_module.MAX_ITERATIONS


# --- Test execute_tool ---

@pytest.mark.asyncio
async def test_execute_tool_unknown_raises():
    """execute_tool rifiuta tool non registrati nel registry."""
    with pytest.raises(ValueError, match="Tool sconosciuto"):
        await execute_tool("nonexistent_tool", {"query": "test"})


@pytest.mark.asyncio
async def test_execute_tool_calls_tavily():
    """execute_tool chiama correttamente search_news con i parametri giusti.

    Nota: usiamo patch.dict su _EXECUTORS (non patch su search_news) perché
    il dizionario salva un riferimento diretto alla funzione al momento
    dell'import. Patchare il nome nel modulo non cambia cosa c'è nel dict.
    """
    fake_response = {"results": [{"title": "Test"}], "query": "AI"}
    mock_search = AsyncMock(return_value=fake_response)

    with patch.dict("agent.tools_registry._EXECUTORS", {"search_news": mock_search}):
        result = await execute_tool("search_news", {"query": "AI", "max_results": 3})

    mock_search.assert_called_once_with(query="AI", max_results=3)
    parsed = json.loads(result)
    assert parsed["query"] == "AI"


# --- Test handle_message (bot.py integration) ---

@pytest.mark.asyncio
async def test_handle_message_calls_process(mocker):
    """handle_message passa il testo a process_message e risponde."""
    from interfaces.telegram.bot import handle_message

    mock_bot = AsyncMock()

    mock_message = MagicMock()
    mock_message.text = "AI news today"
    mock_message.from_user = MagicMock()
    mock_message.from_user.id = 12345
    mock_message.chat.id = 67890
    mock_message.answer = AsyncMock()
    mock_message.bot = mock_bot

    with patch("interfaces.telegram.bot.process_message", new_callable=AsyncMock, return_value="Here are the latest news.") as mock_process:
        await handle_message(mock_message)

    # Verify that the process_message function was called
    mock_process.assert_called_once_with("AI news today")

    # Verify that the typing indicator was sent
    mock_bot.send_chat_action.assert_called_once_with(
        chat_id=mock_message.chat.id, action="typing"
    )
    # Verify that the final answer was sent
    mock_message.answer.assert_called_once_with("Here are the latest news.")



@pytest.mark.asyncio
async def test_handle_message_rejects_non_text():
    """handle_message rifiuta messaggi senza testo (foto, sticker, etc.)."""
    from interfaces.telegram.bot import handle_message

    mock_message = MagicMock()
    mock_message.text = None
    mock_message.answer = AsyncMock()

    await handle_message(mock_message)

    args, _ = mock_message.answer.call_args
    assert "text messages" in args[0].lower()


# --- Test /analyze command (Slow Lane) ---

@pytest.mark.asyncio
async def test_cmd_analyze_launches_background_task():
    """cmd_analyze risponde subito e lancia analyze_query in background."""
    from interfaces.telegram.bot import cmd_analyze

    mock_message = MagicMock()
    mock_message.text = "/analyze AI regulation"
    mock_message.from_user = MagicMock()
    mock_message.from_user.id = 12345
    mock_message.chat.id = 67890
    mock_message.answer = AsyncMock()

    # Patchiamo analyze_query per non chiamare API reali,
    # e asyncio.create_task per verificare che venga lanciata
    with patch("interfaces.telegram.bot.analyze_query", new_callable=AsyncMock) as mock_analyze, \
         patch("interfaces.telegram.bot.asyncio.create_task") as mock_task:
        mock_bot = MagicMock()
        await cmd_analyze(mock_message, mock_bot)

    # Deve rispondere subito con "Analyzing..."
    mock_message.answer.assert_called_once()
    answer_text = mock_message.answer.call_args[0][0]
    assert "analyzing" in answer_text.lower()
    assert "AI regulation" in answer_text

    # Deve lanciare un background task
    mock_task.assert_called_once()


@pytest.mark.asyncio
async def test_cmd_analyze_requires_topic():
    """/analyze senza topic mostra il messaggio di usage."""
    from interfaces.telegram.bot import cmd_analyze

    mock_message = MagicMock()
    mock_message.text = "/analyze"
    mock_message.answer = AsyncMock()
    mock_bot = MagicMock()

    await cmd_analyze(mock_message, mock_bot)

    answer_text = mock_message.answer.call_args[0][0]
    assert "usage" in answer_text.lower()


@pytest.mark.asyncio
async def test_analyze_query_calls_sonnet():
    """analyze_query chiama Tavily, poi Sonnet, poi invia il report."""
    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(
        return_value=_make_text_response("# AI Regulation Analysis\n\n## Key Points\n- Point 1")
    )

    mock_bot = MagicMock()
    mock_bot.send_message = AsyncMock()

    fake_search = json.dumps({"results": [{"title": "AI News"}], "query": "AI regulation"})

    with patch.object(handlers_module, "client", mock_client), \
         patch("interfaces.telegram.handlers.execute_tool", new_callable=AsyncMock, return_value=fake_search):
        from interfaces.telegram.handlers import analyze_query
        await analyze_query("AI regulation", 67890, mock_bot)

    # Deve chiamare Claude (Sonnet) una volta — single shot, no loop
    mock_client.messages.create.assert_called_once()
    # Deve usare il modello Sonnet, non Haiku
    call_kwargs = mock_client.messages.create.call_args[1]
    assert call_kwargs["model"] == "claude-sonnet-4-5-20250929"
    assert call_kwargs["max_tokens"] == 2000
    # Deve mandare il report nella chat
    mock_bot.send_message.assert_called_once()
    sent_text = mock_bot.send_message.call_args[0][1]
    assert "AI Regulation Analysis" in sent_text


@pytest.mark.asyncio
async def test_analyze_query_handles_error():
    """Se analyze_query fallisce, manda un messaggio di errore user-friendly."""
    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(
        side_effect=Exception("API timeout")
    )

    mock_bot = MagicMock()
    mock_bot.send_message = AsyncMock()

    fake_search = json.dumps({"results": [], "query": "fail"})

    with patch.object(handlers_module, "client", mock_client), \
         patch("interfaces.telegram.handlers.execute_tool", new_callable=AsyncMock, return_value=fake_search):
        from interfaces.telegram.handlers import analyze_query
        await analyze_query("failing topic", 67890, mock_bot)

    # Non deve crashare — deve mandare un messaggio di errore
    mock_bot.send_message.assert_called_once()
    error_text = mock_bot.send_message.call_args[0][1]
    assert "failed" in error_text.lower()
