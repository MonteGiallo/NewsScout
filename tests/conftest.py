import pytest
from unittest.mock import MagicMock, AsyncMock
import os

# Set dummy API keys for all tests to avoid AuthenticationErrors on import
os.environ["ANTHROPIC_API_KEY"] = "sk-ant-dummy-key-for-testing"
os.environ["NEWS_API_KEY"] = "dummy-key-for-testing"
os.environ["TAVILY_API_KEY"] = "dummy-key-for-testing"


@pytest.fixture
def mock_job_context():
    """Simula il contesto di lavoro LiveKit."""
    ctx = MagicMock()
    ctx.connect = AsyncMock() # Simula la connessione asincrona
    ctx.room = MagicMock()
    ctx.room.local_participant = MagicMock()
    return ctx

@pytest.fixture
def mock_plugins(mocker):
    """Disabilita i plugin reali (Deepgram/Anthropic) per non usare API Key."""
    # Mockiamo le funzioni factory in worker.py o plugins.py
    mocker.patch("interfaces.voice.worker.get_stt", return_value=MagicMock())
    mocker.patch("interfaces.voice.worker.get_tts", return_value=MagicMock())
    mocker.patch("interfaces.voice.worker.get_vad", return_value=MagicMock())
    mocker.patch("interfaces.voice.worker.get_llm", return_value=MagicMock())
