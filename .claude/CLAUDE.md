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

# Run phase-4 pipeline demo (mock mode, zero API calls)
uv run scripts/test_phase4_pipeline.py
```

## Architecture

### Two-stage pipeline: Fetch → Analyze

The system has two independent components that can be composed into a pipeline:

1. **NewsFetcher** (`newsscout/components/fetcher.py`) — Agentic loop that uses Claude + tool-use to search NewsAPI and synthesize results. Returns a dict with `summary`, `articles`, `tool_calls_made`, `articles_found`.
2. **ArticleAnalyzer** (`newsscout/components/analyzer.py`) — Takes a single article dict and asks Claude to produce structured analysis. Returns an `ArticleAnalysis` Pydantic model (summary, sentiment, topics). No tool-use — single Claude call.

The pipeline script (`scripts/test_phase4_pipeline.py`) demonstrates the composition: fetch articles first, then analyze each one individually.

### Agentic loop pattern (NewsFetcher)

`NewsFetcher` sends messages to Claude with a tool definition (`search_news_api`), then loops (max 5 iterations) processing tool-use responses until Claude emits `end_turn`. Two variants exist: `fetch_news()` (buffered) and `fetch_news_stream()` (yields text chunks via generator). Both system prompt and tool definitions have `cache_control: {"type": "ephemeral"}` for prompt caching.

### CLI vs NewsFetcher streaming

The CLI (`scripts/newsscout_cli.py`) does NOT use `fetch_news_stream()`. It has its own `stream_with_history()` function that accesses `fetcher.client` directly, because it needs to manage multi-turn conversation history across calls (the `messages` list persists between user inputs). `fetch_news_stream()` is single-turn only.

### Mock mode

Both components support `use_mock=True`:
- **NewsFetcher mock**: bypasses only the NewsAPI call (returns hardcoded articles), but still calls Claude for the agentic loop unless tests also mock the client.
- **ArticleAnalyzer mock**: fully mocked — no API calls at all, returns a hardcoded `ArticleAnalysis`.

Tests and demo scripts use mock mode. Test files use `unittest.mock.patch` to replace `self.client` when testing API call structure without hitting Anthropic.

### Pydantic models

`newsscout/models.py` defines `ArticleAnalysis` (summary, sentiment, topics) — used as the structured return type for `ArticleAnalyzer.analyze_article()`.

## Entry points

- `scripts/newsscout_cli.py` — Main interactive CLI with multi-turn conversation
- `scripts/first_call.py` — Minimal single-turn demo without tools
- `scripts/test_phase4_pipeline.py` — Pipeline demo (fetch → analyze)

## Environment

Requires Python >=3.12. Uses `uv` as the package manager. API keys are loaded from `.env` (see `.env.example`):
- `ANTHROPIC_API_KEY` — required
- `NEWS_API_KEY` — required for real searches
- `ANTHROPIC_MODEL` — optional, defaults to `claude-haiku-4-5-20251001`
