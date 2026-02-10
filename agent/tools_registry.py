"""Registry centralizzato dei tool disponibili per Claude.

Definisce gli schema JSON (formato Anthropic tool-use) e il dispatcher
che mappa nome_tool → funzione Python reale.

Perché un file separato da agent.py?
agent.py ha i suoi tool schema hardcoded per search_news_api (NewsAPI).
Qui definiamo gli schema per il Telegram Fast Lane che usa Tavily.
In futuro i due potranno convergere, ma per ora restano separati
per non toccare il core condiviso con la voice interface.
"""

import json
import logging
from typing import Any

from tools.tavily_search import search_news

logger = logging.getLogger(__name__)

# --- Schema: descrive a Claude cosa può fare il tool ---
# Formato richiesto dall'SDK Anthropic per function calling.
# Claude legge "description" per decidere QUANDO usare il tool,
# e "input_schema" per sapere QUALI parametri passare.
TAVILY_TOOL_SCHEMA: dict[str, Any] = {
    "name": "search_news",
    "description": (
        "Search for real-time news articles on a topic. "
        "Use this for recent events, breaking news, or anything "
        "that happened after your knowledge cutoff."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query (e.g., 'AI regulation Europe')",
            },
            "max_results": {
                "type": "integer",
                "description": "Number of results to return (default 5)",
                "default": 5,
            },
        },
        "required": ["query"],
    },
}

# Lista dei tool esposti a Claude — aggiungere qui i prossimi tool
TOOLS: list[dict[str, Any]] = [TAVILY_TOOL_SCHEMA]

# Dispatcher interno: mappa nome → funzione async reale
_EXECUTORS: dict[str, Any] = {
    "search_news": search_news,
}


async def execute_tool(tool_name: str, tool_input: dict[str, Any]) -> str:
    """Esegue un tool per nome e restituisce il risultato come stringa JSON.

    Perché restituisce una stringa e non un dict?
    L'SDK Anthropic si aspetta che il campo "content" del tool_result
    sia una stringa. Serializzando qui, il chiamante non deve preoccuparsene.

    Args:
        tool_name: Nome del tool (deve corrispondere a una chiave in _EXECUTORS)
        tool_input: Parametri da passare al tool (es. {"query": "AI news"})

    Returns:
        Risultato serializzato in JSON (stringa)

    Raises:
        ValueError: Se il tool_name non esiste nel registry
    """
    if tool_name not in _EXECUTORS:
        raise ValueError(f"Tool sconosciuto: {tool_name}")

    logger.info("[ToolRegistry] Executing %s with input: %s", tool_name, tool_input)
    result = await _EXECUTORS[tool_name](**tool_input)
    return json.dumps(result, ensure_ascii=False)
