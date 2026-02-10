import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from interfaces.voice.worker import entrypoint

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
