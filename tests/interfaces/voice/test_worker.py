"""
Test per il voice worker (interfaces/voice/worker.py).

Copre:
- Sequenza di startup happy path (test originale)
- Tool function search_and_analyze_news: filler failure, timeout, risultati malformati, eccezione generica
- Entrypoint error paths: plugin init failure, connect failure, greeting failure, main task failure
"""
import asyncio
import pytest
from unittest.mock import patch, AsyncMock, MagicMock

from interfaces.voice.worker import entrypoint, search_and_analyze_news


# ---------------------------------------------------------------------------
# HAPPY PATH - test originale
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_worker_startup_sequence(mock_job_context, mock_plugins):
    """
    Verifica che:
    1. L'assistant venga inizializzato.
    2. Venga chiamato .start().
    3. Venga tentata la connessione alla room.
    4. Venga inviato il saluto iniziale.
    """

    # Mockiamo SOLO le classi di LiveKit, non asyncio.create_task
    with patch("interfaces.voice.worker.AgentSession") as MockSession, \
         patch("interfaces.voice.worker.Agent") as MockAgent, \
         patch("asyncio.sleep", new_callable=AsyncMock): # Mockiamo sleep per velocità

        # Configurazione del Mock
        session_instance = MockSession.return_value
        session_instance.start = AsyncMock() # start è coroutine
        session_instance.say = AsyncMock()   # say è coroutine

        # ESECUZIONE
        # Lanciamo l'entrypoint con il contesto finto
        await entrypoint(mock_job_context)

        # VERIFICHE (ASSERTIONS)
        # 1. Verifica che l'assistant sia stato avviato
        assert session_instance.start.called, "VoiceAssistant.start() non è stato chiamato"

        # 2. Verifica connessione alla room
        assert mock_job_context.connect.called, "ctx.connect() non è stato chiamato"

        # 3. Verifica del saluto (Greeting)
        assert session_instance.say.called, "Il saluto iniziale (.say) non è stato inviato"

        # Verifica contenuto saluto
        args, _ = session_instance.say.call_args
        greeting_text = args[0]
        assert "Hello" in greeting_text or "News Agent" in greeting_text


# ---------------------------------------------------------------------------
# TOOL FUNCTION — search_and_analyze_news
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_tool_filler_failure_does_not_block_search():
    """
    Se ctx.session.say() (filler) solleva un'eccezione, la ricerca deve
    continuare normalmente e restituire il risultato.
    Il filler è nice-to-have: il suo fallimento non è critico.
    """
    mock_ctx = MagicMock()
    mock_ctx.session.say.side_effect = Exception("TTS filler failed")

    with patch("interfaces.voice.worker.news_agent_brain") as mock_brain:
        mock_brain.fetch_news.return_value = {"summary": "Latest tech news summary"}
        result = await search_and_analyze_news(ctx=mock_ctx, query="tech news")

    assert result == "Latest tech news summary"


@pytest.mark.asyncio
async def test_tool_search_timeout_returns_user_message():
    """
    Se asyncio.wait_for scade (TimeoutError), il tool deve restituire
    un messaggio comprensibile all'utente, non propagare l'eccezione.
    """
    mock_ctx = MagicMock()
    mock_ctx.session.say = MagicMock()  # filler sincrono, non solleva

    # Simuliamo il timeout di 15s come se la ricerca si bloccasse
    with patch("asyncio.wait_for", new_callable=AsyncMock, side_effect=asyncio.TimeoutError):
        result = await search_and_analyze_news(ctx=mock_ctx, query="slow query")

    assert "taking too long" in result.lower()


@pytest.mark.asyncio
async def test_tool_malformed_result_none_returns_fallback():
    """
    Se fetch_news restituisce None, il tool deve restituire il messaggio
    di fallback invece di crashare con AttributeError.
    """
    mock_ctx = MagicMock()
    mock_ctx.session.say = MagicMock()

    with patch("interfaces.voice.worker.news_agent_brain") as mock_brain:
        mock_brain.fetch_news.return_value = None
        result = await search_and_analyze_news(ctx=mock_ctx, query="test")

    assert "wasn't able to find" in result.lower() or "try rephrasing" in result.lower()


@pytest.mark.asyncio
async def test_tool_malformed_result_missing_summary_returns_fallback():
    """
    Se fetch_news restituisce un dict senza la chiave "summary",
    il tool deve rilevarlo e restituire il fallback.
    """
    mock_ctx = MagicMock()
    mock_ctx.session.say = MagicMock()

    with patch("interfaces.voice.worker.news_agent_brain") as mock_brain:
        mock_brain.fetch_news.return_value = {"articles": [], "status": "ok"}
        result = await search_and_analyze_news(ctx=mock_ctx, query="test")

    assert "wasn't able to find" in result.lower() or "try rephrasing" in result.lower()


@pytest.mark.asyncio
async def test_tool_generic_exception_returns_error_message():
    """
    Se fetch_news solleva un'eccezione imprevista, il tool deve restituire
    un messaggio di errore generico — non lo stack trace all'utente.
    """
    mock_ctx = MagicMock()
    mock_ctx.session.say = MagicMock()

    with patch("interfaces.voice.worker.news_agent_brain") as mock_brain:
        mock_brain.fetch_news.side_effect = Exception("Unexpected network error")
        result = await search_and_analyze_news(ctx=mock_ctx, query="test")

    assert "having trouble" in result.lower()
    # Verifica che lo stack trace NON sia esposto all'utente
    assert "Traceback" not in result
    assert "Exception" not in result


# ---------------------------------------------------------------------------
# ENTRYPOINT — error paths
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_entrypoint_plugin_init_failure_returns_early(mock_job_context):
    """
    Se un plugin solleva RuntimeError durante l'init (es. VAD non disponibile),
    l'entrypoint deve logare l'errore e uscire senza tentare la connessione.
    """
    with patch("interfaces.voice.worker.get_vad", side_effect=RuntimeError("Silero VAD failed")), \
         patch("interfaces.voice.worker.get_stt", return_value=MagicMock()), \
         patch("interfaces.voice.worker.get_tts", return_value=MagicMock()), \
         patch("interfaces.voice.worker.get_llm", return_value=MagicMock()), \
         patch("interfaces.voice.worker.AgentSession"), \
         patch("interfaces.voice.worker.Agent"), \
         patch("asyncio.sleep", new_callable=AsyncMock):

        await entrypoint(mock_job_context)

    # La connessione non deve essere tentata se l'init fallisce
    mock_job_context.connect.assert_not_called()


@pytest.mark.asyncio
async def test_entrypoint_connect_failure_returns_early(mock_job_context, mock_plugins):
    """
    Se ctx.connect() solleva un'eccezione, l'entrypoint deve:
    - cancellare il main_task (per non lasciare zombie)
    - uscire senza inviare il saluto
    """
    mock_job_context.connect.side_effect = Exception("LiveKit unreachable")

    with patch("interfaces.voice.worker.AgentSession") as MockSession, \
         patch("interfaces.voice.worker.Agent"), \
         patch("asyncio.sleep", new_callable=AsyncMock):

        session_instance = MockSession.return_value
        session_instance.start = AsyncMock()
        session_instance.say = AsyncMock()

        await entrypoint(mock_job_context)

    # connect è stato tentato
    assert mock_job_context.connect.called
    # il saluto NON deve essere inviato (siamo usciti prima)
    session_instance.say.assert_not_called()


@pytest.mark.asyncio
async def test_entrypoint_greeting_failure_session_continues(mock_job_context, mock_plugins):
    """
    Se il saluto iniziale (assistant.say) fallisce, la sessione deve continuare.
    Il saluto è nice-to-have: il suo fallimento non è critico.
    """
    with patch("interfaces.voice.worker.AgentSession") as MockSession, \
         patch("interfaces.voice.worker.Agent"), \
         patch("asyncio.sleep", new_callable=AsyncMock):

        session_instance = MockSession.return_value
        session_instance.start = AsyncMock()
        # Il saluto fallisce
        session_instance.say = AsyncMock(side_effect=Exception("TTS unavailable"))

        # Non deve sollevare eccezioni
        await entrypoint(mock_job_context)

    # La connessione è comunque avvenuta
    assert mock_job_context.connect.called
    # Il saluto è stato tentato
    assert session_instance.say.called


@pytest.mark.asyncio
async def test_entrypoint_main_task_failure_is_logged(mock_job_context, mock_plugins):
    """
    Se il main_task (assistant.start) solleva un'eccezione durante la sessione,
    l'entrypoint deve catturare l'errore e loggarlo senza propagarlo.
    """
    with patch("interfaces.voice.worker.AgentSession") as MockSession, \
         patch("interfaces.voice.worker.Agent"), \
         patch("asyncio.sleep", new_callable=AsyncMock):

        session_instance = MockSession.return_value
        # start è una coroutine che fallisce quando eseguita come task
        session_instance.start = AsyncMock(side_effect=Exception("Pipeline crashed"))
        session_instance.say = AsyncMock()

        # Non deve sollevare eccezioni — l'errore viene loggato
        await entrypoint(mock_job_context)
