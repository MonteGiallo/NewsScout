# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

NewsScout is an AI-powered news aggregator that uses Claude's tool-use capability to search and summarize news via NewsAPI.org. It implements an agentic loop where Claude decides when to call the `search_news_api` tool, processes results, and synthesizes responses.

## Commands

```bash
# Install dependencies
uv sync

# Run the interactive CLI
uv run scripts/newsscout_cli.py

# Run tests
pytest

# Run a single test file or test
pytest tests/test_fetcher.py
pytest tests/test_caching.py::TestCacheControl::test_system_prompt_has_cache_control
```

## Architecture

**Agentic loop pattern:** The core logic lives in `newsscout/components/fetcher.py` in the `NewsFetcher` class. It sends messages to Claude with a tool definition (`search_news_api`), then loops (max 5 iterations) processing tool-use responses until Claude emits `end_turn`. Two variants exist: `fetch_news()` (buffered) and `fetch_news_stream()` (yields text chunks via generator). Both system prompt and tool definitions have `cache_control: {"type": "ephemeral"}` for prompt caching.

**CLI vs NewsFetcher streaming:** The CLI (`scripts/newsscout_cli.py`) does NOT use `fetch_news_stream()`. It has its own `stream_with_history()` function that accesses `fetcher.client` directly, because it needs to manage multi-turn conversation history across calls (the `messages` list persists between user inputs). `fetch_news_stream()` is single-turn only.

**Entry points:** `scripts/newsscout_cli.py` is the main interactive CLI. `scripts/first_call.py` is a minimal single-turn demo without tools.

**Mock mode:** `NewsFetcher(use_mock=True)` bypasses real API calls, returning hardcoded articles. Tests and `tests/demo_streaming.py` use this mode.

## Environment

Requires Python >=3.12. Uses `uv` as the package manager. API keys are loaded from `.env` (see `.env.example`):
- `ANTHROPIC_API_KEY` — required
- `NEWS_API_KEY` — required for real searches
- `ANTHROPIC_MODEL` — optional, defaults to `claude-haiku-4-5-20251001`
