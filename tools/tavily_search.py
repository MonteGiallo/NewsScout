"""Tool per la ricerca news in tempo reale tramite Tavily API.

Segue il pattern di search_news.py: funzione atomica che interagisce
con un'API esterna e restituisce dati strutturati.

Usa AsyncTavilyClient (basato su httpx) per essere nativamente async,
senza bisogno di wrappare chiamate sync con asyncio.to_thread().
"""

import os
import logging
from typing import Any

from dotenv import load_dotenv
from tavily import AsyncTavilyClient

load_dotenv()

logger = logging.getLogger(__name__)

# Client inizializzato lazy: creato alla prima chiamata, riutilizzato dopo.
# Evita il raise a import-time che romperebbe i test senza API key.
_client: AsyncTavilyClient | None = None


def _get_client() -> AsyncTavilyClient:
    """Crea o restituisce il client Tavily (singleton lazy)."""
    global _client
    if _client is None:
        api_key = os.environ.get("TAVILY_API_KEY", "")
        if not api_key:
            raise ValueError(
                "TAVILY_API_KEY non trovato. "
                "Aggiungi TAVILY_API_KEY al file .env "
                "(vedi .env.example per il formato)."
            )
        _client = AsyncTavilyClient(api_key=api_key)
    return _client


async def search_news(
    query: str, max_results: int = 5
) -> dict[str, Any]:
    """Cerca news in tempo reale usando Tavily.

    Args:
        query: Termine di ricerca (es. "AI regulation")
        max_results: Numero massimo di risultati (default 5)

    Returns:
        Dict con chiavi:
        - "results": lista di dict con title, url, content, score
        - "query": la query originale
        In caso di errore:
        - "error": messaggio di errore
        - "results": lista vuota (graceful degradation)
    """
    try:
        client = _get_client()
        # topic="news" filtra per fonti giornalistiche
        # search_depth="advanced" crawla più fonti (usa più quota)
        response = await client.search(
            query=query,
            search_depth="advanced",
            max_results=max_results,
            topic="news",
        )
        return {
            "results": response.get("results", []),
            "query": query,
        }
    except Exception as e:
        logger.error("[Tavily Error] %s", e)
        return {"error": str(e), "query": query, "results": []}
