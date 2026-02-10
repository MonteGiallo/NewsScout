"""Test per il tool Tavily search.

Tutti i test usano mock — nessuna chiamata API reale.
Il client AsyncTavilyClient viene mockato per simulare le risposte
di Tavily senza consumare quota (free tier: 1000 ricerche/mese).
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

import tools.tavily_search as tavily_module
from tools.tavily_search import search_news


# Risposta fake che simula il formato reale di Tavily
FAKE_TAVILY_RESPONSE = {
    "results": [
        {
            "title": "AI Regulation Update 2025",
            "url": "https://example.com/ai-regulation",
            "content": "New regulations proposed for AI systems...",
            "score": 0.95,
        },
        {
            "title": "EU AI Act Implementation",
            "url": "https://example.com/eu-ai-act",
            "content": "The EU AI Act enters its implementation phase...",
            "score": 0.88,
        },
    ]
}


@pytest.fixture(autouse=True)
def reset_tavily_client():
    """Reset il singleton del client prima di ogni test.

    Senza questo, il client creato in un test "sopravvive"
    al test successivo (perché è una variabile di modulo).
    """
    tavily_module._client = None
    yield
    tavily_module._client = None


@pytest.fixture
def mock_tavily_client():
    """Mocka AsyncTavilyClient per evitare chiamate API reali."""
    mock_client = MagicMock()
    # search è async, quindi va mockato come AsyncMock
    mock_client.search = AsyncMock(return_value=FAKE_TAVILY_RESPONSE)

    with patch.object(tavily_module, "_client", mock_client):
        yield mock_client


@pytest.mark.asyncio
async def test_search_news_returns_results(mock_tavily_client):
    """Verifica che search_news restituisca risultati nel formato corretto."""
    result = await search_news("AI regulation", max_results=3)

    assert "results" in result
    assert "query" in result
    assert result["query"] == "AI regulation"
    assert len(result["results"]) == 2  # dal fake response


@pytest.mark.asyncio
async def test_search_news_passes_correct_params(mock_tavily_client):
    """Verifica che i parametri vengano passati correttamente a Tavily."""
    await search_news("Python news", max_results=3)

    # Verifica che il client sia stato chiamato con i parametri giusti
    mock_tavily_client.search.assert_called_once_with(
        query="Python news",
        search_depth="advanced",
        max_results=3,
        topic="news",
    )


@pytest.mark.asyncio
async def test_search_news_error_handling(mock_tavily_client):
    """Verifica graceful degradation: errore API → risultati vuoti, no crash."""
    # Simula un errore dal client Tavily
    mock_tavily_client.search = AsyncMock(
        side_effect=Exception("API rate limit exceeded")
    )

    result = await search_news("test query")

    # Non deve crashare — restituisce dict con errore e results vuoti
    assert "error" in result
    assert "rate limit" in result["error"]
    assert result["results"] == []
    assert result["query"] == "test query"


@pytest.mark.asyncio
async def test_search_news_missing_api_key():
    """Verifica che senza API key l'errore venga gestito."""
    # Rimuovi la API key dall'ambiente
    with patch.dict("os.environ", {}, clear=False):
        with patch.dict("os.environ", {"TAVILY_API_KEY": ""}):
            result = await search_news("test query")

    # L'errore da _get_client viene catturato dal try/except
    assert "error" in result
    assert result["results"] == []
