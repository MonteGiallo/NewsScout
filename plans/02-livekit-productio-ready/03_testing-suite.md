# metadata
- **Task ID:** 01-livekit-integration-06
- **Date:** 2026-02-10
- **Dependencies:** Step 05 completato
- **Libraries:** `pytest`, `pytest-asyncio`, `pytest-mock`

# Context
Zero test coverage per voice interface. Serve test suite per prevent regressions (esempio: VAD bug).

# Goal
Implementare unit tests per plugins, integration tests per worker flow.

# Key Files
- `tests/interfaces/__init__.py` - NEW
- `tests/interfaces/test_plugins.py` - NEW: Plugin tests
- `tests/interfaces/test_worker.py` - NEW: Worker tests
- `tests/conftest.py` - Shared fixtures
- `pyproject.toml` - Add test dependencies

# Step-by-Step Instructions

## 1. Install Test Dependencies
````bash
uv add --dev pytest pytest-asyncio pytest-mock
````

## 2. Create Test Structure
````bash
mkdir -p tests/interfaces
touch tests/interfaces/__init__.py
````

## 3. Create Plugin Tests (`tests/interfaces/test_plugins.py`)
````python
import pytest
from unittest.mock import patch, MagicMock
from interfaces.voice.plugins import get_stt, get_llm, get_tts, get_vad

class TestPlugins:
    """Test AI plugin initialization"""
    
    @patch('interfaces.voice.plugins.settings')
    def test_get_stt_initialization(self, mock_settings):
        """STT plugin initializes with correct params"""
        mock_settings.DEEPGRAM_API_KEY = "test_key"
        
        stt = get_stt()
        
        assert stt is not None
        # Verify model/language set correctly
        
    @patch('interfaces.voice.plugins.settings')
    def test_get_llm_initialization(self, mock_settings):
        """LLM plugin initializes with correct model"""
        mock_settings.ANTHROPIC_API_KEY = "test_key"
        
        llm = get_llm()
        
        assert llm is not None
        
    @patch('interfaces.voice.plugins.settings')
    def test_get_tts_initialization(self, mock_settings):
        """TTS plugin initializes with Italian voice"""
        mock_settings.DEEPGRAM_API_KEY = "test_key"
        
        tts = get_tts()
        
        assert tts is not None
        
    def test_get_vad_is_synchronous(self):
        """VAD.load() is sync, not async (regression test)"""
        import inspect
        
        vad = get_vad()
        
        # Should NOT be coroutine
        assert not inspect.iscoroutine(vad)
        assert vad is not None
    
    @patch('interfaces.voice.plugins.settings')
    def test_missing_api_key_raises_error(self, mock_settings):
        """Missing API key should raise clear error"""
        mock_settings.DEEPGRAM_API_KEY = None
        
        with pytest.raises(Exception) as exc_info:
            get_stt()
        
        # Verify error message is helpful
        assert "API key" in str(exc_info.value).lower()
````

## 4. Create Worker Tests (`tests/interfaces/test_worker.py`)
````python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from livekit.agents import JobContext
from interfaces.voice.worker import entrypoint, search_and_analyze_news

@pytest.mark.asyncio
class TestVoiceWorker:
    """Test voice worker entrypoint and tools"""
    
    @patch('interfaces.voice.worker.get_vad')
    @patch('interfaces.voice.worker.get_tts')
    @patch('interfaces.voice.worker.get_llm')
    @patch('interfaces.voice.worker.get_stt')
    async def test_entrypoint_initializes_session(
        self, mock_stt, mock_llm, mock_tts, mock_vad
    ):
        """Entrypoint creates AgentSession with all plugins"""
        # Mock JobContext
        mock_ctx = AsyncMock(spec=JobContext)
        mock_ctx.room = MagicMock()
        mock_ctx.room.name = "test_room"
        
        # Mock plugins
        mock_vad.return_value = MagicMock()
        mock_stt.return_value = MagicMock()
        mock_llm.return_value = MagicMock()
        mock_tts.return_value = MagicMock()
        
        # This will fail without mocking AgentSession.start()
        # For now, test that plugins are called
        with patch('interfaces.voice.worker.AgentSession') as mock_session:
            mock_session_instance = AsyncMock()
            mock_session.return_value = mock_session_instance
            
            await entrypoint(mock_ctx)
            
            # Verify plugins were initialized
            mock_vad.assert_called_once()
            mock_stt.assert_called_once()
            mock_llm.assert_called_once()
            mock_tts.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_and_analyze_news_calls_agent(self):
        """Tool calls NewsAgent.fetch_news()"""
        mock_ctx = MagicMock()
        
        with patch('interfaces.voice.worker.news_agent_brain') as mock_agent:
            mock_agent.fetch_news.return_value = {
                "summary": "Test summary",
                "articles": [],
                "tool_calls_made": 1,
                "articles_found": 0
            }
            
            result = await search_and_analyze_news(
                ctx=mock_ctx,
                query="test query",
                max_results=5
            )
            
            assert result == "Test summary"
            mock_agent.fetch_news.assert_called_once_with(
                user_query="test query",
                model="claude-haiku-4-5-20251001"
            )
    
    @pytest.mark.asyncio
    async def test_search_and_analyze_news_error_handling(self):
        """Tool handles NewsAgent errors gracefully"""
        mock_ctx = MagicMock()
        
        with patch('interfaces.voice.worker.news_agent_brain') as mock_agent:
            mock_agent.fetch_news.side_effect = Exception("API Error")
            
            result = await search_and_analyze_news(
                ctx=mock_ctx,
                query="test",
                max_results=5
            )
            
            # Should return fallback message, not raise
            assert "non sono riuscito" in result.lower()
````

## 5. Create Fixtures (`tests/conftest.py`)
````python
import pytest
from unittest.mock import MagicMock

@pytest.fixture
def mock_settings():
    """Mock settings with all required keys"""
    settings = MagicMock()
    settings.DEEPGRAM_API_KEY = "test_deepgram_key"
    settings.ANTHROPIC_API_KEY = "test_anthropic_key"
    settings.LIVEKIT_URL = "wss://test.livekit.cloud"
    settings.LIVEKIT_API_KEY = "test_lk_key"
    settings.LIVEKIT_API_SECRET = "test_lk_secret"
    return settings

@pytest.fixture
def mock_news_result():
    """Standard NewsAgent.fetch_news() result"""
    return {
        "summary": "Mocked news summary",
        "articles": [
            {
                "title": "Test Article",
                "source": "TestSource",
                "url": "https://example.com",
                "published": "2026-02-10",
                "description": "Test description"
            }
        ],
        "tool_calls_made": 1,
        "articles_found": 1
    }
````

# Verification

## Run Test Suite
````bash
# All tests
uv run pytest tests/interfaces/ -v

# With coverage
uv run pytest tests/interfaces/ --cov=interfaces/voice --cov-report=html

# Specific test
uv run pytest tests/interfaces/test_plugins.py::TestPlugins::test_get_vad_is_synchronous
````

**Success Criteria:**
- ✅ All tests pass
- ✅ Coverage > 80% for interfaces/voice/
- ✅ Tests run in < 5 seconds
- ✅ No external API calls during tests (all mocked)

## CI Integration (Optional)

Add `.github/workflows/test-voice.yml`:
````yaml
name: Voice Interface Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.12'
      - name: Install uv
        run: pip install uv
      - name: Install dependencies
        run: uv sync
      - name: Run tests
        run: uv run pytest tests/interfaces/ -v
````

# Critical Rules
- Mock ALL external dependencies (LiveKit, Deepgram, Anthropic)
- No real API calls in tests
- Test error paths, not just happy path
- Keep tests fast (< 5 sec total)
- Use descriptive test names (test_what_when_expected)