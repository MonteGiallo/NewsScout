# Step 02: Tavily Search Tool Integration

## Goal
Create Tavily search tool following existing tool pattern, test independently, add to tool registry. Validates Tavily API key and real-time search functionality.

## Previous Context
Depends on: None (tool layer independent of bot).
References: Existing tools in `/tools/` for pattern.

## Files
- `.env` (modify): Add Tavily API key
- `tools/tavily_search.py` (create): Tavily search implementation
- `tools/__init__.py` (modify): Export new tool
- `tests/tools/test_tavily.py` (create): Tavily tool tests

## Pre-Verification
```bash
git status  # Expect: on feature/telegram-bot
uv run pytest tests/tools/  # Expect: existing tool tests pass
```

## Implementation

### Get Tavily API Key
1. Visit https://tavily.com
2. Sign up (free tier: 1000 searches/month)
3. Copy API key from dashboard

### Update Environment
Add to `.env`:
```env
TAVILY_API_KEY=tvly-your_api_key_here
```

### Create Tavily Tool
`tools/tavily_search.py`:
```python
import os
from typing import Any
from tavily import TavilyClient

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY not found in environment")

client = TavilyClient(api_key=TAVILY_API_KEY)

async def search_news(query: str, max_results: int = 5) -> dict[str, Any]:
    """
    Search real-time news using Tavily.
    
    Args:
        query: Search query (e.g., "AI regulation")
        max_results: Number of results (default 5)
    
    Returns:
        {
            "results": [{"title": str, "url": str, "content": str, "published_date": str}],
            "query": str
        }
    """
    try:
        response = client.search(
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
        return {"error": str(e), "query": query, "results": []}
```

### Update Tool Registry
`tools/__init__.py` (add):
```python
from tools.tavily_search import search_news as tavily_search_news

__all__ = [
    # ... existing exports
    "tavily_search_news",
]
```

### Add Dependency
```bash
uv add tavily-python
```

## Validation
Create `tests/tools/test_tavily.py`:
```python
import pytest
from tools.tavily_search import search_news

@pytest.mark.asyncio
async def test_tavily_search_basic():
    result = await search_news("Python 3.13", max_results=3)
    assert "results" in result
    assert len(result["results"]) <= 3
    assert result["query"] == "Python 3.13"

@pytest.mark.asyncio
async def test_tavily_search_error_handling():
    # Test with invalid query
    result = await search_news("", max_results=1)
    assert "error" in result or "results" in result
```

Run test:
```bash
uv run pytest tests/tools/test_tavily.py -v
# Expect: 2 passed (may use 2 Tavily API calls)
```

Manual verification:
```bash
# Python REPL
uv run python
>>> import asyncio
>>> from tools.tavily_search import search_news
>>> result = asyncio.run(search_news("AI news today"))
>>> print(result["results"][0]["title"])  # Should show recent news
```

## Clean State
```bash
git add .
git commit -m "feat(telegram): step 02 - tavily search tool"
```

## Notes
- Tavily free tier: 1000 searches/month (log usage in production)
- `search_depth="advanced"` crawls more sources (uses more quota)
- Error handling returns graceful degradation (empty results vs crash)
- Step 03 connects this tool to agent's Claude function calling